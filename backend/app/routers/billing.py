import hashlib
import hmac
import json
import os
import time
from datetime import UTC, datetime, timedelta

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.permissions import ROLE_SUPER_ADMIN
from app.core.ratelimit import limiter
from app.models import (
    MANUAL_PAYMENT_PENDING,
    ManualPaymentRequest,
    Payment,
    User,
)
from app.services.entitlements import is_pro
from app.services.payment_proofs import delete_proof_file, resolve_proof_path, validate_and_store_payment_proof
from app.services.pro_access import FREE_FEATURES, PLAN_CATALOG, get_plan
from app.services.settings import get_settings

router = APIRouter(prefix="/api/billing", tags=["billing"])

STRIPE_API = "https://api.stripe.com/v1"

PLANS = [
    {
        "id": "free",
        "name": "Free",
        "price_monthly": 0,
        "price_yearly": 0,
        "features": FREE_FEATURES,
    },
    {
        "id": "pro_monthly",
        "name": "Pro monthly",
        "price_monthly": 5,
        "price_yearly": None,
        "currency": "USD",
        "features": PLAN_CATALOG["pro_monthly"]["features"],
    },
    {
        "id": "pro_yearly",
        "name": "Pro yearly",
        "price_monthly": None,
        "price_yearly": 40,
        "currency": "USD",
        "features": PLAN_CATALOG["pro_yearly"]["features"],
    },
]

PLAN_CONFIG = {
    "pro_monthly": {"amount": 500, "interval": "month", "name": "Scholario Pro (monthly)", "days": 31},
    "pro_yearly": {"amount": 4000, "interval": "year", "name": "Scholario Pro (yearly)", "days": 365},
}


def _manual_settings(db: Session) -> dict:
    settings = get_settings(db)
    manual = settings.get("manual_payments") if isinstance(settings.get("manual_payments"), dict) else {}
    flags = settings.get("flags") if isinstance(settings.get("flags"), dict) else {}
    return {"settings": settings, "manual": manual, "flags": flags}


def _manual_enabled(db: Session) -> bool:
    return bool(_manual_settings(db)["flags"].get("manual_payments_enabled", True))


def _manual_plan_config(db: Session, plan_id: str) -> dict:
    plan = get_plan(plan_id)
    if plan is None:
        raise HTTPException(status_code=400, detail="Unknown plan", headers={"X-Error-Code": "PLAN_UNKNOWN"})
    manual = _manual_settings(db)["manual"]
    plans = manual.get("plans") if isinstance(manual.get("plans"), dict) else {}
    override = plans.get(plan_id) if isinstance(plans.get(plan_id), dict) else {}
    amount = override.get("amount", 1500 if plan_id == "pro_monthly" else 12000)
    currency = str(override.get("currency") or manual.get("currency") or "PKR").upper()
    try:
        amount_value = float(amount)
    except (TypeError, ValueError):
        amount_value = 1500.0 if plan_id == "pro_monthly" else 12000.0
    return {
        "id": plan_id,
        "name": plan["name"],
        "amount": amount_value,
        "currency": currency,
        "interval": plan["interval"],
        "features": plan["features"],
    }


def _normalize_reference(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().split())
    return cleaned[:120] or None


def _proof_filename(item: ManualPaymentRequest) -> str | None:
    return item.proof_original_name or (item.proof_file_key.rsplit("/", 1)[-1] if item.proof_file_key else None)


class CheckoutRequest(BaseModel):
    plan: str = Field(min_length=3, max_length=40)


def stripe_enabled() -> bool:
    return bool(os.getenv("STRIPE_SECRET_KEY", "").strip())


def _frontend_base() -> str:
    return os.getenv("FRONTEND_BASE_URL", "http://localhost:3000").rstrip("/")


def _plan_expiry(plan: str | None) -> datetime:
    days = PLAN_CONFIG.get(plan or "", {}).get("days", 31)
    return datetime.now(UTC) + timedelta(days=days)


def _verify_stripe_signature(payload: bytes, header: str, secret: str) -> bool:
    timestamp: str | None = None
    signatures: list[str] = []
    for part in header.split(","):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        if key == "t":
            timestamp = value
        elif key == "v1":
            signatures.append(value)
    if not timestamp or not signatures:
        return False
    try:
        if abs(time.time() - int(timestamp)) > 300:
            return False
    except ValueError:
        return False
    signed = f"{timestamp}.".encode() + payload
    expected = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, candidate) for candidate in signatures)


def _event_metadata(obj: dict) -> dict:
    metadata = obj.get("metadata") or {}
    if not metadata:
        subscription_details = obj.get("subscription_details") or {}
        metadata = subscription_details.get("metadata") or {}
    if not metadata:
        parent = obj.get("parent") or {}
        parent_details = parent.get("subscription_details") or {}
        metadata = parent_details.get("metadata") or {}
    return metadata


def _record_success(
    db: Session,
    *,
    provider_ref: str,
    user_id: int,
    plan: str | None,
    amount: float | None,
    currency: str | None,
    event: dict,
) -> None:
    existing = db.scalar(select(Payment).where(Payment.provider_ref == provider_ref))
    if existing is not None and existing.status == "succeeded":
        return
    payment = existing or Payment(provider="stripe", provider_ref=provider_ref, user_id=user_id)
    payment.user_id = user_id
    payment.status = "succeeded"
    payment.plan = plan
    payment.amount = amount
    payment.currency = currency
    payment.raw_json = event
    if existing is None:
        db.add(payment)
    user = db.get(User, user_id)
    if user is not None:
        user.plan = "pro"
        user.plan_expires_at = _plan_expiry(plan)
    db.commit()


@router.get("/plans")
def plans(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    flags = _manual_settings(db)["flags"]
    checkout_visible = bool(flags.get("stripe_checkout_visible", False))
    return {
        "plans": PLANS,
        "current_plan": user.plan,
        "checkout_enabled": stripe_enabled() and checkout_visible,
        "manual_payments_enabled": bool(flags.get("manual_payments_enabled", True)),
        "stripe_checkout_visible": checkout_visible,
    }


@router.post("/checkout")
@limiter.limit("10/minute")
def checkout(
    payload: CheckoutRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    config = PLAN_CONFIG.get(payload.plan)
    if config is None:
        raise HTTPException(
            status_code=400, detail="Unknown plan", headers={"X-Error-Code": "PLAN_UNKNOWN"}
        )
    flags = _manual_settings(db)["flags"]
    if not bool(flags.get("stripe_checkout_visible", False)):
        raise HTTPException(
            status_code=403,
            detail="Online card checkout is temporarily unavailable. Please use manual payment verification.",
            headers={"X-Error-Code": "CHECKOUT_DISABLED"},
        )
    secret = os.getenv("STRIPE_SECRET_KEY", "").strip()
    if not secret:
        raise HTTPException(
            status_code=503,
            detail="No payment provider is configured",
            headers={"X-Error-Code": "PAYMENTS_DISABLED"},
        )
    base = _frontend_base()
    form = {
        "mode": "subscription",
        "success_url": f"{base}/billing?checkout=success",
        "cancel_url": f"{base}/billing?checkout=cancelled",
        "client_reference_id": str(user.id),
        "customer_email": user.email,
        "metadata[user_id]": str(user.id),
        "metadata[plan]": payload.plan,
        "subscription_data[metadata][user_id]": str(user.id),
        "subscription_data[metadata][plan]": payload.plan,
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "usd",
        "line_items[0][price_data][unit_amount]": str(config["amount"]),
        "line_items[0][price_data][recurring][interval]": config["interval"],
        "line_items[0][price_data][product_data][name]": config["name"],
    }
    try:
        response = httpx.post(
            f"{STRIPE_API}/checkout/sessions",
            data=form,
            headers={"Authorization": f"Bearer {secret}"},
            timeout=20,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail="Could not reach the payment provider. Please try again.",
            headers={"X-Error-Code": "PAYMENT_UNAVAILABLE"},
        ) from exc
    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail="The payment provider rejected the checkout request.",
            headers={"X-Error-Code": "PAYMENT_ERROR"},
        )
    session = response.json()
    return {"url": session.get("url"), "id": session.get("id")}


@router.post("/webhook/stripe")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)) -> dict:
    secret = os.getenv("STRIPE_WEBHOOK_SECRET", "").strip()
    if not secret:
        raise HTTPException(
            status_code=503,
            detail="Webhook secret is not configured",
            headers={"X-Error-Code": "PAYMENTS_DISABLED"},
        )
    payload = await request.body()
    if not _verify_stripe_signature(payload, request.headers.get("stripe-signature", ""), secret):
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook signature",
            headers={"X-Error-Code": "STRIPE_SIGNATURE_INVALID"},
        )
    try:
        event = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook payload",
            headers={"X-Error-Code": "STRIPE_PAYLOAD_INVALID"},
        ) from exc

    event_type = event.get("type")
    obj = (event.get("data") or {}).get("object") or {}
    metadata = _event_metadata(obj)

    if event_type == "checkout.session.completed":
        user_id = obj.get("client_reference_id") or metadata.get("user_id")
        provider_ref = obj.get("id")
        if user_id and provider_ref:
            amount_total = obj.get("amount_total")
            _record_success(
                db,
                provider_ref=str(provider_ref),
                user_id=int(user_id),
                plan=metadata.get("plan"),
                amount=(amount_total / 100) if amount_total is not None else None,
                currency=obj.get("currency"),
                event=event,
            )
    elif event_type == "invoice.paid":
        user_id = metadata.get("user_id")
        provider_ref = obj.get("id")
        if user_id and provider_ref:
            amount_paid = obj.get("amount_paid")
            _record_success(
                db,
                provider_ref=str(provider_ref),
                user_id=int(user_id),
                plan=metadata.get("plan"),
                amount=(amount_paid / 100) if amount_paid is not None else None,
                currency=obj.get("currency"),
                event=event,
            )

    return {"received": True}


@router.get("/history")
def history(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[dict]:
    rows = db.scalars(
        select(Payment).where(Payment.user_id == user.id).order_by(Payment.created_at.desc()).limit(50)
    ).all()
    return [
        {
            "id": row.id,
            "provider": row.provider,
            "reference": row.provider_ref,
            "amount": row.amount,
            "currency": row.currency,
            "plan": row.plan,
            "status": row.status,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]

def _can_access_manual_proof(user: User, item: ManualPaymentRequest) -> bool:
    return user.role == ROLE_SUPER_ADMIN or item.user_id == user.id


@router.get("/manual-requests/{request_id}/proof")
def manual_payment_proof(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    item = db.get(ManualPaymentRequest, request_id)
    if item is None or not _can_access_manual_proof(user, item):
        raise HTTPException(status_code=404, detail="Payment request not found", headers={"X-Error-Code": "MANUAL_REQUEST_NOT_FOUND"})
    path = resolve_proof_path(item.proof_file_key)
    return FileResponse(path, media_type=item.proof_content_type or "application/octet-stream", filename=item.proof_original_name or path.name)

def _manual_request_dict(item: ManualPaymentRequest) -> dict:
    return {
        "id": item.id,
        "plan_id": item.plan_id,
        "expected_amount": item.expected_amount,
        "currency": item.currency,
        "payment_method": item.payment_method,
        "sender_name": item.sender_name,
        "sender_phone": item.sender_phone,
        "transaction_reference": item.transaction_reference,
        "status": item.status,
        "rejection_reason": item.rejection_reason,
        "review_note": item.review_note,
        "submitted_at": item.submitted_at.isoformat() if item.submitted_at else None,
        "reviewed_at": item.reviewed_at.isoformat() if item.reviewed_at else None,
        "proof_filename": _proof_filename(item),
        "proof_url": f"/api/billing/manual-requests/{item.id}/proof",
    }


@router.get("/manual-payment/config")
def manual_payment_config(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    info = _manual_settings(db)
    manual = info["manual"]
    methods = manual.get("methods") if isinstance(manual.get("methods"), list) else []
    enabled_methods = []
    for method in methods:
        if not isinstance(method, dict):
            continue
        method_id = str(method.get("id") or "").strip().lower()
        if method_id not in {"easypaisa", "jazzcash"}:
            continue
        enabled_methods.append(
            {
                "id": method_id,
                "label": str(method.get("label") or method_id.title()),
                "account_title": str(method.get("account_title") or ""),
                "account_number": str(method.get("account_number") or ""),
                "instructions": str(method.get("instructions") or ""),
                "enabled": bool(method.get("enabled", True)),
            }
        )
    pending = db.scalar(
        select(ManualPaymentRequest.id)
        .where(ManualPaymentRequest.user_id == user.id, ManualPaymentRequest.status == MANUAL_PAYMENT_PENDING)
        .order_by(ManualPaymentRequest.submitted_at.desc())
    )
    plans = [_manual_plan_config(db, "pro_monthly"), _manual_plan_config(db, "pro_yearly")]
    return {
        "enabled": _manual_enabled(db),
        "methods": enabled_methods,
        "plans": plans,
        "instructions": str(manual.get("instructions") or ""),
        "currency": str(manual.get("currency") or "PKR").upper(),
        "reference_required": bool(manual.get("reference_required", False)),
        "max_upload_mb": int(manual.get("max_upload_mb") or 5),
        "active_pending_request_id": pending,
    }


@router.get("/manual-requests/me")
def my_manual_requests(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[dict]:
    rows = db.scalars(
        select(ManualPaymentRequest)
        .where(ManualPaymentRequest.user_id == user.id)
        .order_by(ManualPaymentRequest.submitted_at.desc())
        .limit(50)
    ).all()
    return [_manual_request_dict(row) for row in rows]


@router.post("/manual-requests", status_code=201)
@limiter.limit("10/minute")
def submit_manual_request(
    request: Request,
    plan_id: str = Form(...),
    sender_name: str = Form(...),
    payment_phone: str = Form(...),
    payment_method: str = Form(...),
    transaction_reference: str | None = Form(None),
    screenshot: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    if not _manual_enabled(db):
        raise HTTPException(status_code=403, detail="Manual payments are currently disabled.", headers={"X-Error-Code": "MANUAL_PAYMENTS_DISABLED"})
    plan = _manual_plan_config(db, plan_id.strip())
    method = payment_method.strip().lower()
    manual = _manual_settings(db)["manual"]
    methods = manual.get("methods") if isinstance(manual.get("methods"), list) else []
    allowed = {
        str(item.get("id") or "").strip().lower()
        for item in methods
        if isinstance(item, dict) and bool(item.get("enabled", True))
    }
    if method not in {"easypaisa", "jazzcash"} or method not in allowed:
        raise HTTPException(status_code=400, detail="Select a valid payment method.", headers={"X-Error-Code": "PAYMENT_METHOD_INVALID"})

    clean_name = " ".join(sender_name.strip().split())
    clean_phone = " ".join(payment_phone.strip().split())
    reference = _normalize_reference(transaction_reference)
    if len(clean_name) < 2:
        raise HTTPException(status_code=400, detail="Sender name is required.", headers={"X-Error-Code": "SENDER_NAME_REQUIRED"})
    if len(clean_phone) < 7:
        raise HTTPException(status_code=400, detail="Payment phone number is required.", headers={"X-Error-Code": "SENDER_PHONE_REQUIRED"})
    if bool(manual.get("reference_required", False)) and not reference:
        raise HTTPException(status_code=400, detail="Transaction reference is required.", headers={"X-Error-Code": "REFERENCE_REQUIRED"})

    pending = db.scalar(
        select(ManualPaymentRequest.id).where(
            ManualPaymentRequest.user_id == user.id,
            ManualPaymentRequest.status == MANUAL_PAYMENT_PENDING,
        )
    )
    if pending:
        raise HTTPException(status_code=409, detail="You already have a pending payment request.", headers={"X-Error-Code": "PENDING_REQUEST_EXISTS"})

    if reference:
        existing_ref = db.scalar(
            select(ManualPaymentRequest.id).where(
                func.lower(ManualPaymentRequest.transaction_reference) == reference.lower(),
                ManualPaymentRequest.status != "rejected",
            )
        )
        if existing_ref:
            raise HTTPException(status_code=409, detail="This transaction reference was already submitted.", headers={"X-Error-Code": "DUPLICATE_REFERENCE"})

    max_mb = int(manual.get("max_upload_mb") or 5)
    proof = validate_and_store_payment_proof(screenshot, user_id=user.id, max_mb=max_mb)
    item = ManualPaymentRequest(
        user_id=user.id,
        plan_id=plan["id"],
        expected_amount=float(plan["amount"]),
        currency=str(plan["currency"]),
        payment_method=method,
        sender_name=clean_name[:200],
        sender_phone=clean_phone[:40],
        transaction_reference=reference,
        proof_file_key=proof["file_key"],
        proof_original_name=proof["original_name"],
        proof_content_type=proof["content_type"],
        proof_size_bytes=proof["size_bytes"],
        status=MANUAL_PAYMENT_PENDING,
    )
    db.add(item)
    try:
        db.commit()
    except Exception:
        db.rollback()
        delete_proof_file(proof["file_key"])
        raise
    db.refresh(item)
    return {"request": _manual_request_dict(item), "message": "Payment request submitted for verification."}


@router.get("/pro-benefits")
def pro_benefits(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    settings = get_settings(db)
    limits = settings.get("limits") if isinstance(settings.get("limits"), dict) else {}
    pro = is_pro(user)
    return {
        "plan": user.plan,
        "is_pro": pro,
        "plan_expires_at": user.plan_expires_at.isoformat() if user.plan_expires_at else None,
        "features": [
            {
                "name": "Scholarship matches",
                "available": True,
                "description": f"Free accounts can view up to {int(limits.get('free_results', 30))} matched opportunities per request. Pro accounts can view up to {int(limits.get('pro_results', 100))}.",
                "access": "Open Scholarships and run your match.",
            },
            {
                "name": "Saved documents",
                "available": True,
                "description": f"Free accounts can save up to {int(limits.get('free_documents', 5))} documents. Pro removes the fixed free document cap used by the current app.",
                "access": "Open Documents/Templates and create or duplicate a document.",
            },
            {
                "name": "Premium templates",
                "available": pro,
                "description": "Premium templates are available to active Pro accounts.",
                "access": "Open Templates and choose a premium template.",
            },
            {
                "name": "Workspace tools",
                "available": True,
                "description": "Tracker, checklist, saved scholarships, advisor, SOP tools, visa guidance, and notifications are available to signed-in users.",
                "access": "Use the dashboard navigation.",
            },
        ],
    }
