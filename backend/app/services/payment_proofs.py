from __future__ import annotations

import os
import secrets
from pathlib import Path

from fastapi import HTTPException, UploadFile

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_PIXELS = 25_000_000
MIN_DIMENSION = 100
MAX_DIMENSION = 10_000


def data_dir() -> Path:
    return Path(os.getenv("DATA_DIR", "./data")).resolve()


def proofs_root() -> Path:
    root = data_dir() / "payment_proofs"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _ext_for(upload: UploadFile, content_type: str) -> str:
    ext = Path(upload.filename or "").suffix.lower()
    if ext == ".jpeg":
        ext = ".jpg"
    if ext in ALLOWED_EXTENSIONS:
        return ".jpg" if ext == ".jpeg" else ext
    return ALLOWED_IMAGE_TYPES[content_type]


def _validate_dimensions(width: int, height: int) -> None:
    if width < MIN_DIMENSION or height < MIN_DIMENSION:
        raise HTTPException(
            status_code=400,
            detail="Screenshot image is too small to verify.",
            headers={"X-Error-Code": "PROOF_IMAGE_TOO_SMALL"},
        )
    if width > MAX_DIMENSION or height > MAX_DIMENSION or width * height > MAX_IMAGE_PIXELS:
        raise HTTPException(
            status_code=400,
            detail="Screenshot image dimensions are too large.",
            headers={"X-Error-Code": "PROOF_IMAGE_TOO_LARGE"},
        )


def _read_limited(upload: UploadFile, max_bytes: int) -> bytes:
    data = upload.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"Screenshot must be {max_bytes // (1024 * 1024)} MB or smaller.",
            headers={"X-Error-Code": "PROOF_TOO_LARGE"},
        )
    if not data:
        raise HTTPException(
            status_code=400,
            detail="Screenshot file is empty.",
            headers={"X-Error-Code": "PROOF_EMPTY"},
        )
    return data


def validate_and_store_payment_proof(upload: UploadFile, *, user_id: int, max_mb: int = 5) -> dict:
    content_type = (upload.content_type or "").lower().strip()
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Screenshot must be a JPG, PNG, or WEBP image.",
            headers={"X-Error-Code": "PROOF_TYPE_INVALID"},
        )

    max_bytes = max(1, int(max_mb)) * 1024 * 1024
    data = _read_limited(upload, max_bytes)

    try:
        from PIL import Image, UnidentifiedImageError  # type: ignore
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Image validation is not available on the server.",
            headers={"X-Error-Code": "PROOF_VALIDATION_UNAVAILABLE"},
        ) from exc

    try:
        from io import BytesIO

        with Image.open(BytesIO(data)) as image:
            image.verify()
        with Image.open(BytesIO(data)) as image:
            image.load()
            fmt = (image.format or "").upper()
            width, height = image.size
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is not a valid image.",
            headers={"X-Error-Code": "PROOF_IMAGE_INVALID"},
        ) from exc

    expected = {
        "JPEG": "image/jpeg",
        "PNG": "image/png",
        "WEBP": "image/webp",
    }.get(fmt)
    if expected is None or expected != content_type:
        raise HTTPException(
            status_code=400,
            detail="Screenshot file content does not match its type.",
            headers={"X-Error-Code": "PROOF_TYPE_MISMATCH"},
        )
    _validate_dimensions(width, height)

    ext = _ext_for(upload, content_type)
    user_dir = proofs_root() / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    name = f"{secrets.token_hex(16)}{ext}"
    path = user_dir / name
    path.write_bytes(data)

    return {
        "file_key": f"{user_id}/{name}",
        "original_name": (upload.filename or name)[:255],
        "content_type": content_type,
        "size_bytes": len(data),
        "width": width,
        "height": height,
    }


def resolve_proof_path(file_key: str) -> Path:
    root = proofs_root()
    candidate = (root / file_key).resolve()
    if root not in candidate.parents:
        raise HTTPException(status_code=404, detail="Proof not found", headers={"X-Error-Code": "PROOF_NOT_FOUND"})
    if not candidate.is_file():
        raise HTTPException(status_code=404, detail="Proof not found", headers={"X-Error-Code": "PROOF_NOT_FOUND"})
    return candidate


def delete_proof_file(file_key: str | None) -> None:
    if not file_key:
        return
    try:
        path = resolve_proof_path(file_key)
    except HTTPException:
        return
    try:
        path.unlink(missing_ok=True)
    except OSError:
        return


def proof_download_name(file_key: str | None, original_name: str | None = None) -> str:
    name = (original_name or "").strip()
    if name:
        return name.replace("\\", "/").rsplit("/", 1)[-1]
    if file_key:
        return file_key.rsplit("/", 1)[-1]
    return "payment-proof"
