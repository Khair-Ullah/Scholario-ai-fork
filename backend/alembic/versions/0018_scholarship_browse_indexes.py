"""add browse query indexes for scholarships

Revision ID: 0018_scholarship_browse_indexes
Revises: 0017_scholarship_source_file
Create Date: 2026-12-12
"""

from alembic import op

revision = "0018_scholarship_browse_indexes"
down_revision = "0017_scholarship_source_file"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_scholarships_is_active", "scholarships", ["is_active"])
    op.create_index(
        "ix_scholarships_selection_ratio_percent", "scholarships", ["selection_ratio_percent"]
    )


def downgrade() -> None:
    op.drop_index("ix_scholarships_selection_ratio_percent", table_name="scholarships")
    op.drop_index("ix_scholarships_is_active", table_name="scholarships")
