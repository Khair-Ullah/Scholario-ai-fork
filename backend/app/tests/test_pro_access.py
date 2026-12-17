from datetime import UTC, datetime

from app.services.pro_access import grant_pro_access, plan_expiry
from app.services.settings import _merge, DEFAULT_SETTINGS


class DummyUser:
    def __init__(self, plan="free", plan_expires_at=None):
        self.plan = plan
        self.plan_expires_at = plan_expires_at


def test_plan_expiry_extends_active_subscription():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    current = datetime(2026, 1, 10, tzinfo=UTC)
    expires = plan_expiry("pro_monthly", from_time=now, current_expires_at=current)
    assert expires.isoformat().startswith("2026-02-")


def test_plan_expiry_starts_now_for_expired_subscription():
    now = datetime(2026, 1, 10, tzinfo=UTC)
    current = datetime(2026, 1, 1, tzinfo=UTC)
    expires = plan_expiry("pro_monthly", from_time=now, current_expires_at=current)
    assert expires.isoformat().startswith("2026-02-")


def test_grant_pro_access_sets_user_and_returns_before_after():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    user = DummyUser(plan="free", plan_expires_at=None)
    result = grant_pro_access(user, plan_id="pro_yearly", now=now)
    assert user.plan == "pro"
    assert user.plan_expires_at is not None
    assert result["after"]["plan"] == "pro"
    assert result["before"]["plan"] == "free"


def test_settings_merge_preserves_manual_payment_methods():
    merged = _merge(DEFAULT_SETTINGS, {"manual_payments": {"currency": "PKR", "reference_required": True}})
    assert merged["manual_payments"]["currency"] == "PKR"
    assert merged["manual_payments"]["reference_required"] is True
    assert len(merged["manual_payments"]["methods"]) == 2
