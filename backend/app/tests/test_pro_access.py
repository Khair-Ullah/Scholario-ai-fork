from datetime import UTC, datetime

from app.services.pro_access import MANUAL_PLAN_CATALOG, grant_pro_access, plan_expiry
from app.services.settings import _merge, DEFAULT_SETTINGS, _normalize_manual_payments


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


def test_manual_plan_catalog_uses_updated_pkr_prices():
    assert MANUAL_PLAN_CATALOG["pro_monthly"]["amount"] == 500
    assert MANUAL_PLAN_CATALOG["pro_monthly"]["days"] == 31
    assert MANUAL_PLAN_CATALOG["pro_yearly"]["amount"] == 1000
    assert MANUAL_PLAN_CATALOG["pro_yearly"]["days"] == 365
    assert all(plan["currency"] == "PKR" for plan in MANUAL_PLAN_CATALOG.values())


def test_settings_merge_preserves_manual_payment_methods():
    merged = _merge(DEFAULT_SETTINGS, {"manual_payments": {"currency": "PKR", "reference_required": True}})
    normalized = _normalize_manual_payments(merged["manual_payments"])
    assert normalized["currency"] == "PKR"
    assert normalized["reference_required"] is True
    assert [method["id"] for method in normalized["methods"]] == ["easypaisa", "jazzcash", "nayapay"]
    assert all(method["account_title"] == "Khair Ullah" for method in normalized["methods"])
    assert all(method["account_number"] == "03171960225" for method in normalized["methods"])


def test_settings_normalization_replaces_legacy_prices():
    normalized = _normalize_manual_payments({"plans": {"pro_monthly": {"amount": 1500}, "pro_yearly": {"amount": 12000}}})
    assert normalized["plans"]["pro_monthly"]["amount"] == 500
    assert normalized["plans"]["pro_yearly"]["amount"] == 1000
