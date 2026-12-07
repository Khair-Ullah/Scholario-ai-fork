"""add scholarship source_file

Revision ID: 0017_scholarship_source_file
Revises: 0016_demo_student
Create Date: 2026-03-11
"""

import sqlalchemy as sa

from alembic import op

revision = "0017_scholarship_source_file"
down_revision = "0016_demo_student"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("scholarships") as batch_op:
        batch_op.add_column(sa.Column("source_file", sa.String(length=255), nullable=True))
        batch_op.create_index("ix_scholarships_source_file", ["source_file"])


def downgrade() -> None:
    with op.batch_alter_table("scholarships") as batch_op:
        batch_op.drop_index("ix_scholarships_source_file")
        batch_op.drop_column("source_file")
