"""add news image and detail

Revision ID: 20260830_0021
Revises: 20260830_0020
Create Date: 2026-08-30 19:10:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260830_0021"
down_revision: str | Sequence[str] | None = "20260830_0020"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "news_articles",
        sa.Column("image_url", sa.String(length=1200), nullable=True),
    )
    op.add_column(
        "news_articles",
        sa.Column(
            "detailed_summary",
            sa.Text(),
            server_default="",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("news_articles", "detailed_summary")
    op.drop_column("news_articles", "image_url")
