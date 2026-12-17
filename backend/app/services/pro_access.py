from datetime import UTC, datetime, timedelta
from typing import Any

from app.models import User

PLAN_CATALOG: dict[str, dict[str, Any]] = {
    "pro_monthly": {
        "id": "pro_monthly",
        "name": "Pro monthly",
        "interval": "month",
        "days": 31,
        "stripe_amount_cents": 500,
        "stripe_currency": "USD",
        "features": [
            "Higher scholarship match limits",
            "Unlimited saved documents",
            "Premium templates",
        ],
    },
    "pro_yearly": {
        "id": "pro_yearly",
        "name": "Pro yearly",
        "interval": "year",
        "days": 365,
        "stripe_amount_cents": 4000,
        "stripe_currency": "USD",
        "features": [
            "All Pro features",
            "Annual billing",
            "Premium templates",
        ],
    },
}

MANUAL_PLAN_CATALOG: dict[str, dict[str, Any]] = {
    "pro_monthly": {
        "id": "pro_monthly",
        "name": "Pro Monthly",
        "days": 31,
        "amount": 500,
        "currency": "PKR",
    },
    "pro_yearly": {
        "id": "pro_yearly",
        "name": "Pro Yearly",
        "days": 365,
        "amount": 1000,
        "currency": "PKR",
    },
}

FREE_FEATURES = ["30 matched opportunities", "5 saved documents", "Basic application tools"]


def get_manual_plan(plan_id: str | None) -> dict[str, Any] | None:
    if not plan_id:
        return None
    return MANUAL_PLAN_CATALOG.get(plan_id)


def get_plan(plan_id: str | None) -> dict[str, Any] | None:
    if not plan_id:
        return None
    return PLAN_CATALOG.get(plan_id)


def require_plan(plan_id: str | None) -> dict[str, Any]:
    plan = get_plan(plan_id)
    if plan is None:
        raise ValueError("Unknown plan")
    return plan


def as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def plan_expiry(
    plan_id: str | None,
    *,
    from_time: datetime | None = None,
    current_expires_at: datetime | None = None,
) -> datetime:
    plan = require_plan(plan_id)
    now = as_utc(from_time) or datetime.now(UTC)
    current = as_utc(current_expires_at)
    base = current if current and current > now else now
    return base + timedelta(days=int(plan["days"]))


def grant_pro_access(
    user: User,
    *,
    plan_id: str | None = None,
    now: datetime | None = None,
    expires_at: datetime | None = None,
) -> dict[str, Any]:
    resolved_plan = get_plan(plan_id)
    effective_now = as_utc(now) or datetime.now(UTC)
    if expires_at is not None:
        new_expiry = as_utc(expires_at)
    elif resolved_plan is not None:
        new_expiry = plan_expiry(plan_id, from_time=effective_now, current_expires_at=user.plan_expires_at)
    else:
        current = as_utc(user.plan_expires_at)
        base = current if current and current > effective_now else effective_now
        new_expiry = base + timedelta(days=31)

    before = {
        "plan": user.plan,
        "plan_expires_at": as_utc(user.plan_expires_at).isoformat() if as_utc(user.plan_expires_at) else None,
    }
    user.plan = "pro"
    user.plan_expires_at = new_expiry
    after = {
        "plan": user.plan,
        "plan_expires_at": new_expiry.isoformat() if new_expiry else None,
    }
    return {
        "plan_id": plan_id or "pro_manual",
        "plan_name": resolved_plan["name"] if resolved_plan else "Pro",
        "expires_at": new_expiry,
        "before": before,
        "after": after,
        "extended": bool(before["plan_expires_at"] and before["plan_expires_at"] > effective_now.isoformat()),
    }
