"""add issue creator display preference

Revision ID: 20260830_0016
Revises: 20260830_0015
Create Date: 2026-08-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260830_0016"
down_revision: str | None = "20260830_0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_requests") as batch_op:
        batch_op.add_column(
            sa.Column(
                "show_creator_name",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )
        batch_op.add_column(
            sa.Column("pending_show_creator_name", sa.Boolean(), nullable=True)
        )

    with op.batch_alter_table("issues") as batch_op:
        batch_op.add_column(
            sa.Column(
                "show_creator_name",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("issues") as batch_op:
        batch_op.drop_column("show_creator_name")

    with op.batch_alter_table("issue_requests") as batch_op:
        batch_op.drop_column("pending_show_creator_name")
        batch_op.drop_column("show_creator_name")
