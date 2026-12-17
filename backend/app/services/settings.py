import os
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Setting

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
        "instructions": "Send payment to one of the configured accounts, then submit the transaction details and screenshot for verification.",
        "reference_required": False,
        "max_upload_mb": 5,
        "methods": [
            {
                "id": "easypaisa",
                "label": "Easypaisa",
                "account_title": "",
                "account_number": "",
                "instructions": "",
                "enabled": True,
            },
            {
                "id": "jazzcash",
                "label": "JazzCash",
                "account_title": "",
                "account_number": "",
                "instructions": "",
                "enabled": True,
            },
        ],
        "plans": {
            "pro_monthly": {"amount": 1500, "currency": "PKR"},
            "pro_yearly": {"amount": 12000, "currency": "PKR"},
        },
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


def get_settings(db: Session) -> dict[str, Any]:
    rows = {row.key: row.value for row in db.scalars(select(Setting)).all()}
    return _merge(DEFAULT_SETTINGS, rows)


def save_settings(db: Session, payload: dict[str, Any], commit: bool = True) -> dict[str, Any]:
    current = get_settings(db)
    for key, value in payload.items():
        if key not in DEFAULT_SETTINGS:
            continue
        if isinstance(DEFAULT_SETTINGS[key], dict) and isinstance(value, dict):
            current[key] = _merge(DEFAULT_SETTINGS[key], {**(current.get(key) or {}), **value})
        else:
            current[key] = value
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
