from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

MANUAL_PAYMENT_PENDING = "pending"
MANUAL_PAYMENT_APPROVED = "approved"
MANUAL_PAYMENT_REJECTED = "rejected"
MANUAL_PAYMENT_STATUSES = {
    MANUAL_PAYMENT_PENDING,
    MANUAL_PAYMENT_APPROVED,
    MANUAL_PAYMENT_REJECTED,
}


class ManualPaymentRequest(Base):
    __tablename__ = "manual_payment_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    plan_id: Mapped[str] = mapped_column(String(40), nullable=False)
    expected_amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="PKR", nullable=False)
    payment_method: Mapped[str] = mapped_column(String(40), nullable=False)
    sender_name: Mapped[str] = mapped_column(String(200), nullable=False)
    sender_phone: Mapped[str] = mapped_column(String(40), nullable=False)
    transaction_reference: Mapped[str | None] = mapped_column(String(120), index=True)
    proof_file_key: Mapped[str] = mapped_column(String(500), nullable=False)
    proof_original_name: Mapped[str | None] = mapped_column(String(255))
    proof_content_type: Mapped[str | None] = mapped_column(String(100))
    proof_size_bytes: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(
        String(20), default=MANUAL_PAYMENT_PENDING, nullable=False, index=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    review_note: Mapped[str | None] = mapped_column(Text)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    approved_payment_id: Mapped[int | None] = mapped_column(
        ForeignKey("payments.id", ondelete="SET NULL"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
