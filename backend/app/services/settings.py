import os
from copy import deepcopy
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Setting
from app.services.pro_access import MANUAL_PLAN_CATALOG

MANUAL_ACCOUNT_TITLE = "Khair Ullah"
MANUAL_ACCOUNT_NUMBER = "03171960225"

MANUAL_METHOD_DEFAULTS: list[dict[str, Any]] = [
    {
        "id": "easypaisa",
        "label": "Easypaisa",
        "logo_url": "/images/payment-methods/easypaisa.png",
        "account_title": MANUAL_ACCOUNT_TITLE,
        "account_number": MANUAL_ACCOUNT_NUMBER,
        "instructions": "Open Easypaisa, transfer the plan amount to the account below, then enter the transaction ID and upload the payment screenshot.",
        "qr_image": "",
        "enabled": True,
    },
    {
        "id": "jazzcash",
        "label": "JazzCash",
        "logo_url": "/images/payment-methods/jazzcash.png",
        "account_title": MANUAL_ACCOUNT_TITLE,
        "account_number": MANUAL_ACCOUNT_NUMBER,
        "instructions": "Open JazzCash, transfer the plan amount to the account below, then enter the transaction ID and upload the payment screenshot.",
        "qr_image": "",
        "enabled": True,
    },
    {
        "id": "nayapay",
        "label": "NayaPay",
        "logo_url": "/images/payment-methods/nayapay.png",
        "account_title": MANUAL_ACCOUNT_TITLE,
        "account_number": MANUAL_ACCOUNT_NUMBER,
        "instructions": "Open NayaPay, transfer the plan amount to the account below, then enter the transaction ID and upload the payment screenshot.",
        "qr_image": "",
        "enabled": True,
    },
]

MANUAL_METHOD_IDS = {method["id"] for method in MANUAL_METHOD_DEFAULTS}

DEFAULT_SETTINGS: dict[str, Any] = {
    "ai_provider": os.getenv("AI_PROVIDER", "mock"),
    "flags": {
        "registration_enabled": True,
        "ai_enabled": True,
        "announcements_enabled": True,
        "stripe_checkout_visible": False,
        "manual_payments_enabled": True,
    },
    "limits": {
        "free_results": 30,
        "pro_results": 100,
        "free_documents": 5,
    },
    "manual_payments": {
        "currency": "PKR",
        "instructions": "Transfer the exact plan amount from the selected payment method, then submit the transaction details and screenshot for admin verification.",
        "reference_required": False,
        "max_upload_mb": 5,
        "methods": deepcopy(MANUAL_METHOD_DEFAULTS),
        "plans": deepcopy(MANUAL_PLAN_CATALOG),
    },
}


def _merge(defaults: dict[str, Any], stored: Any) -> dict[str, Any]:
    stored = stored if isinstance(stored, dict) else {}
    merged: dict[str, Any] = {}
    for key, value in defaults.items():
        if isinstance(value, dict):
            merged[key] = _merge(value, stored.get(key))
        else:
            merged[key] = stored.get(key, value)
    for key, value in stored.items():
        if key not in merged:
            merged[key] = value
    return merged


def _safe_qr_image(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    cleaned = value.strip()
    if cleaned.startswith("data:image/") and ";base64," in cleaned and len(cleaned) <= 2_000_000:
        return cleaned
    if cleaned.startswith("/images/") and len(cleaned) <= 500:
        return cleaned
    return ""


def _normalize_manual_payments(value: Any) -> dict[str, Any]:
    stored = value if isinstance(value, dict) else {}
    normalized = deepcopy(DEFAULT_SETTINGS["manual_payments"])
    for key, item in stored.items():
        if key not in {"methods", "plans"}:
            normalized[key] = item

    stored_methods: dict[str, dict[str, Any]] = {}
    methods = stored.get("methods")
    if isinstance(methods, list):
        for item in methods:
            if not isinstance(item, dict):
                continue
            method_id = str(item.get("id") or "").strip().lower()
            if method_id:
                stored_methods[method_id] = item

    normalized_methods: list[dict[str, Any]] = []
    for default in DEFAULT_SETTINGS["manual_payments"]["methods"]:
        method = {**default, **stored_methods.get(default["id"], {})}
        method["id"] = default["id"]
        method["label"] = str(method.get("label") or default["label"])
        method["logo_url"] = str(method.get("logo_url") or default["logo_url"])
        method["account_title"] = str(method.get("account_title") or "")
        method["account_number"] = str(method.get("account_number") or "")
        method["instructions"] = str(method.get("instructions") or "")
        method["qr_image"] = _safe_qr_image(method.get("qr_image"))
        method["enabled"] = bool(method.get("enabled", True))
        normalized_methods.append(method)
    normalized["methods"] = normalized_methods
    normalized["plans"] = deepcopy(MANUAL_PLAN_CATALOG)
    return normalized


def get_settings(db: Session) -> dict[str, Any]:
    rows = {row.key: row.value for row in db.scalars(select(Setting)).all()}
    settings = _merge(DEFAULT_SETTINGS, rows)
    settings["manual_payments"] = _normalize_manual_payments(settings.get("manual_payments"))
    return settings


def save_settings(db: Session, payload: dict[str, Any], commit: bool = True) -> dict[str, Any]:
    current = get_settings(db)
    for key, value in payload.items():
        if key not in DEFAULT_SETTINGS:
            continue
        if isinstance(DEFAULT_SETTINGS[key], dict) and isinstance(value, dict):
            current[key] = _merge(DEFAULT_SETTINGS[key], {**(current.get(key) or {}), **value})
        else:
            current[key] = value
    current["manual_payments"] = _normalize_manual_payments(current.get("manual_payments"))
    for key, value in current.items():
        row = db.get(Setting, key)
        if row is None:
            db.add(Setting(key=key, value=value))
        else:
            row.value = value
    if commit:
        db.commit()
    return current


def free_result_limit(db: Session) -> int:
    limits = get_settings(db).get("limits", {})
    try:
        return max(1, int(limits.get("free_results", 30)))
    except (TypeError, ValueError):
        return 30


def pro_result_limit(db: Session) -> int:
    limits = get_settings(db).get("limits", {})
    try:
        return max(1, int(limits.get("pro_results", 100)))
    except (TypeError, ValueError):
        return 100


def free_document_limit(db: Session) -> int:
    limits = get_settings(db).get("limits", {})
    try:
        return max(1, int(limits.get("free_documents", 5)))
    except (TypeError, ValueError):
        return 5
