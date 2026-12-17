from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ManualPaymentConfigMethod(BaseModel):
    id: str
    label: str
    account_title: str | None = None
    account_number: str | None = None
    instructions: str | None = None
    enabled: bool = True


class ManualPaymentConfigPlan(BaseModel):
    id: str
    name: str
    amount: float
    currency: str
    interval: str | None = None
    features: list[str] = []


class ManualPaymentConfig(BaseModel):
    enabled: bool
    methods: list[ManualPaymentConfigMethod]
    plans: list[ManualPaymentConfigPlan]
    instructions: str | None = None
    currency: str = "PKR"
    reference_required: bool = False
    max_upload_mb: int = 5
    active_pending_request_id: int | None = None


class ManualPaymentRequestPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plan_id: str
    expected_amount: float
    currency: str
    payment_method: str
    sender_name: str
    sender_phone: str
    transaction_reference: str | None = None
    status: str
    rejection_reason: str | None = None
    review_note: str | None = None
    submitted_at: datetime
    reviewed_at: datetime | None = None
    proof_filename: str | None = None


class ManualPaymentAdminRequest(ManualPaymentRequestPublic):
    user_id: int
    user_email: str | None = None
    user_full_name: str | None = None
    reviewed_by: int | None = None
    reviewer_email: str | None = None
    approved_payment_id: int | None = None
    proof_url: str | None = None


class ManualPaymentReviewAction(BaseModel):
    note: str | None = Field(default=None, max_length=1000)


class ManualPaymentRejectAction(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)
    note: str | None = Field(default=None, max_length=1000)
