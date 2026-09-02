"""add display name privacy setting

Revision ID: 20260903_0040
Revises: 20260903_0039
Create Date: 2026-09-03 01:20:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260903_0040"
down_revision: str | Sequence[str] | None = "20260903_0039"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "show_display_name_on_profile",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            )
        )
        batch_op.alter_column("show_display_name_on_profile", server_default=None)


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("show_display_name_on_profile")
