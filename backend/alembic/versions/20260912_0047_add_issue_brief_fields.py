"""add issue brief fields

Revision ID: 20260912_0047
Revises: 20260910_0046
Create Date: 2026-09-12 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260912_0047"
down_revision: str | Sequence[str] | None = "20260910_0046"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("issue_requests", sa.Column("issue_type", sa.String(length=80), nullable=True))
    op.add_column(
        "issue_requests", sa.Column("short_summary", sa.String(length=220), nullable=True)
    )
    op.add_column(
        "issue_requests", sa.Column("urgency_level", sa.String(length=40), nullable=True)
    )
    op.add_column("issue_requests", sa.Column("why_now", sa.Text(), nullable=True))
    op.add_column(
        "issue_requests",
        sa.Column("public_interest_reason", sa.Text(), nullable=True),
    )
    op.add_column(
        "issue_requests", sa.Column("pending_issue_type", sa.String(length=80), nullable=True)
    )
    op.add_column(
        "issue_requests",
        sa.Column("pending_short_summary", sa.String(length=220), nullable=True),
    )
    op.add_column(
        "issue_requests",
        sa.Column("pending_urgency_level", sa.String(length=40), nullable=True),
    )
    op.add_column("issue_requests", sa.Column("pending_why_now", sa.Text(), nullable=True))
    op.add_column(
        "issue_requests",
        sa.Column("pending_public_interest_reason", sa.Text(), nullable=True),
    )
    op.create_index(
        "ix_issue_requests_issue_type", "issue_requests", ["issue_type"], unique=False
    )
    op.create_index(
        "ix_issue_requests_urgency_level",
        "issue_requests",
        ["urgency_level"],
        unique=False,
    )

    op.add_column("issues", sa.Column("issue_type", sa.String(length=80), nullable=True))
    op.add_column("issues", sa.Column("short_summary", sa.String(length=220), nullable=True))
    op.add_column("issues", sa.Column("urgency_level", sa.String(length=40), nullable=True))
    op.add_column("issues", sa.Column("why_now", sa.Text(), nullable=True))
    op.add_column("issues", sa.Column("public_interest_reason", sa.Text(), nullable=True))
    op.create_index("ix_issues_issue_type", "issues", ["issue_type"], unique=False)
    op.create_index(
        "ix_issues_urgency_level", "issues", ["urgency_level"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_issues_urgency_level", table_name="issues")
    op.drop_index("ix_issues_issue_type", table_name="issues")
    op.drop_column("issues", "public_interest_reason")
    op.drop_column("issues", "why_now")
    op.drop_column("issues", "urgency_level")
    op.drop_column("issues", "short_summary")
    op.drop_column("issues", "issue_type")

    op.drop_index("ix_issue_requests_urgency_level", table_name="issue_requests")
    op.drop_index("ix_issue_requests_issue_type", table_name="issue_requests")
    op.drop_column("issue_requests", "pending_public_interest_reason")
    op.drop_column("issue_requests", "pending_why_now")
    op.drop_column("issue_requests", "pending_urgency_level")
    op.drop_column("issue_requests", "pending_short_summary")
    op.drop_column("issue_requests", "pending_issue_type")
    op.drop_column("issue_requests", "public_interest_reason")
    op.drop_column("issue_requests", "why_now")
    op.drop_column("issue_requests", "urgency_level")
    op.drop_column("issue_requests", "short_summary")
    op.drop_column("issue_requests", "issue_type")
