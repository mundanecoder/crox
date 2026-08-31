"""add profile visibility

Revision ID: 20260831_0025
Revises: 20260831_0024
Create Date: 2026-08-31 23:20:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260831_0025"
down_revision: str | Sequence[str] | None = "20260831_0024"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "profile_visibility",
            sa.String(),
            nullable=False,
            server_default="public",
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "profile_visibility")
