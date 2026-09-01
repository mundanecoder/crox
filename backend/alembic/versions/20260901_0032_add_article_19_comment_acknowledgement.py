"""add article 19 comment acknowledgement

Revision ID: 20260901_0032
Revises: 20260901_0031
Create Date: 2026-09-01 03:10:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260901_0032"
down_revision: str | Sequence[str] | None = "20260901_0031"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "article_19_comment_acknowledged_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "article_19_comment_acknowledged_at")
