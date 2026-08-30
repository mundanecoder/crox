"""add issue help needed fields

Revision ID: 20260830_0018
Revises: 20260830_0017
Create Date: 2026-08-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260830_0018"
down_revision: str | None = "20260830_0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_requests") as batch_op:
        batch_op.add_column(
            sa.Column("requested_help_types", sa.JSON(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("approved_help_types", sa.JSON(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("pending_requested_help_types", sa.JSON(), nullable=True)
        )

    with op.batch_alter_table("issues") as batch_op:
        batch_op.add_column(
            sa.Column("approved_help_types", sa.JSON(), nullable=True)
        )

    op.execute("UPDATE issue_requests SET requested_help_types = '[]' WHERE requested_help_types IS NULL")
    op.execute("UPDATE issue_requests SET approved_help_types = '[]' WHERE approved_help_types IS NULL")
    op.execute("UPDATE issues SET approved_help_types = '[]' WHERE approved_help_types IS NULL")


def downgrade() -> None:
    with op.batch_alter_table("issues") as batch_op:
        batch_op.drop_column("approved_help_types")

    with op.batch_alter_table("issue_requests") as batch_op:
        batch_op.drop_column("pending_requested_help_types")
        batch_op.drop_column("approved_help_types")
        batch_op.drop_column("requested_help_types")
