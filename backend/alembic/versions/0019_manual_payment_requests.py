"""add manual payment requests

Revision ID: 0019_manual_payment_requests
Revises: 0018_scholarship_browse_indexes
Create Date: 2026-12-16
"""

import sqlalchemy as sa
from alembic import op

revision = "0019_manual_payment_requests"
down_revision = "0018_scholarship_browse_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "manual_payment_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("plan_id", sa.String(length=40), nullable=False),
        sa.Column("expected_amount", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False, server_default="PKR"),
        sa.Column("payment_method", sa.String(length=40), nullable=False),
        sa.Column("sender_name", sa.String(length=200), nullable=False),
        sa.Column("sender_phone", sa.String(length=40), nullable=False),
        sa.Column("transaction_reference", sa.String(length=120), nullable=True),
        sa.Column("proof_file_key", sa.String(length=500), nullable=False),
        sa.Column("proof_original_name", sa.String(length=255), nullable=True),
        sa.Column("proof_content_type", sa.String(length=100), nullable=True),
        sa.Column("proof_size_bytes", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("review_note", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("approved_payment_id", sa.Integer(), sa.ForeignKey("payments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_manual_payment_requests_status",
        ),
    )
    op.create_index("ix_manual_payment_requests_user_id", "manual_payment_requests", ["user_id"])
    op.create_index("ix_manual_payment_requests_status", "manual_payment_requests", ["status"])
    op.create_index(
        "ix_manual_payment_requests_transaction_reference",
        "manual_payment_requests",
        ["transaction_reference"],
    )
    op.create_index("ix_manual_payment_requests_submitted_at", "manual_payment_requests", ["submitted_at"])
    op.create_index("ix_manual_payment_requests_reviewed_by", "manual_payment_requests", ["reviewed_by"])
    op.create_index(
        "ix_manual_payment_requests_approved_payment_id",
        "manual_payment_requests",
        ["approved_payment_id"],
    )
    op.create_index(
        "ix_manual_payment_requests_user_status",
        "manual_payment_requests",
        ["user_id", "status"],
    )
    op.create_index(
        "ix_manual_payment_requests_status_submitted_at",
        "manual_payment_requests",
        ["status", "submitted_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_manual_payment_requests_status_submitted_at", table_name="manual_payment_requests")
    op.drop_index("ix_manual_payment_requests_user_status", table_name="manual_payment_requests")
    op.drop_index("ix_manual_payment_requests_approved_payment_id", table_name="manual_payment_requests")
    op.drop_index("ix_manual_payment_requests_reviewed_by", table_name="manual_payment_requests")
    op.drop_index("ix_manual_payment_requests_submitted_at", table_name="manual_payment_requests")
    op.drop_index("ix_manual_payment_requests_transaction_reference", table_name="manual_payment_requests")
    op.drop_index("ix_manual_payment_requests_status", table_name="manual_payment_requests")
    op.drop_index("ix_manual_payment_requests_user_id", table_name="manual_payment_requests")
    op.drop_table("manual_payment_requests")
