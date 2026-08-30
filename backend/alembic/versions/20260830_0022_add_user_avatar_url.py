"""add user avatar url

Revision ID: 20260830_0022
Revises: 20260830_0021
Create Date: 2026-08-30 22:20:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260830_0022"
down_revision: str | Sequence[str] | None = "20260830_0021"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("avatar_url", sa.String(length=1200), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "avatar_url")
