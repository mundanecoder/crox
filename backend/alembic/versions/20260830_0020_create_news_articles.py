"""create news articles

Revision ID: 20260830_0020
Revises: 20260830_0019
Create Date: 2026-08-30 18:30:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260830_0020"
down_revision: str | Sequence[str] | None = "20260830_0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "news_articles",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("url_hash", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("url", sa.String(length=1200), nullable=False),
        sa.Column("source_name", sa.String(length=180), nullable=False),
        sa.Column("source_url", sa.String(length=1200), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("scope", sa.String(length=40), nullable=False),
        sa.Column("query", sa.String(length=180), nullable=False),
        sa.Column("state", sa.String(length=80), nullable=True),
        sa.Column("district", sa.String(length=80), nullable=True),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("geography_level", sa.String(length=40), nullable=False),
        sa.Column("detected_state", sa.String(length=80), nullable=True),
        sa.Column("detected_district", sa.String(length=80), nullable=True),
        sa.Column("topics", sa.JSON(), nullable=False),
        sa.Column("civic_relevance", sa.Integer(), nullable=False),
        sa.Column("classification_summary", sa.Text(), nullable=False),
        sa.Column("classification_status", sa.String(length=40), nullable=False),
        sa.Column("raw_payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("url_hash"),
    )
    op.create_index(
        op.f("ix_news_articles_category"),
        "news_articles",
        ["category"],
        unique=False,
    )
    op.create_index(
        op.f("ix_news_articles_civic_relevance"),
        "news_articles",
        ["civic_relevance"],
        unique=False,
    )
    op.create_index(
        op.f("ix_news_articles_classification_status"),
        "news_articles",
        ["classification_status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_news_articles_created_at"),
        "news_articles",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_news_articles_district"),
        "news_articles",
        ["district"],
        unique=False,
    )
    op.create_index(
        op.f("ix_news_articles_published_at"),
        "news_articles",
        ["published_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_news_articles_query"),
        "news_articles",
        ["query"],
        unique=False,
    )
    op.create_index(
        op.f("ix_news_articles_scope"),
        "news_articles",
        ["scope"],
        unique=False,
    )
    op.create_index(
        op.f("ix_news_articles_state"),
        "news_articles",
        ["state"],
        unique=False,
    )
    op.create_index(
        op.f("ix_news_articles_url_hash"),
        "news_articles",
        ["url_hash"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_news_articles_url_hash"), table_name="news_articles")
    op.drop_index(op.f("ix_news_articles_state"), table_name="news_articles")
    op.drop_index(op.f("ix_news_articles_scope"), table_name="news_articles")
    op.drop_index(op.f("ix_news_articles_query"), table_name="news_articles")
    op.drop_index(op.f("ix_news_articles_published_at"), table_name="news_articles")
    op.drop_index(op.f("ix_news_articles_district"), table_name="news_articles")
    op.drop_index(op.f("ix_news_articles_created_at"), table_name="news_articles")
    op.drop_index(
        op.f("ix_news_articles_classification_status"),
        table_name="news_articles",
    )
    op.drop_index(op.f("ix_news_articles_civic_relevance"), table_name="news_articles")
    op.drop_index(op.f("ix_news_articles_category"), table_name="news_articles")
    op.drop_table("news_articles")
