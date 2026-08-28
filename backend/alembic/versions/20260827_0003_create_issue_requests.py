"""create issue requests

Revision ID: 20260827_0003
Revises: 20260827_0002
Create Date: 2026-08-27
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260827_0003"
down_revision: str | None = "20260827_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issue_requests",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("creator_user_id", sa.String(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("topic", sa.String(length=80), nullable=False),
        sa.Column("scope", sa.String(length=40), nullable=False),
        sa.Column("location", sa.String(length=160), nullable=False),
        sa.Column("evidence_note", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("reviewed_by_user_id", sa.String(), nullable=True),
        sa.Column("review_reason", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["creator_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_issue_requests_creator_user_id", "issue_requests", ["creator_user_id"]
    )
    op.create_index("ix_issue_requests_status", "issue_requests", ["status"])
    op.create_index("ix_issue_requests_topic", "issue_requests", ["topic"])
    op.create_index("ix_issue_requests_scope", "issue_requests", ["scope"])
    op.create_index("ix_issue_requests_created_at", "issue_requests", ["created_at"])
    op.create_index(
        "ix_issue_requests_reviewed_by_user_id",
        "issue_requests",
        ["reviewed_by_user_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_issue_requests_reviewed_by_user_id", table_name="issue_requests")
    op.drop_index("ix_issue_requests_created_at", table_name="issue_requests")
    op.drop_index("ix_issue_requests_scope", table_name="issue_requests")
    op.drop_index("ix_issue_requests_topic", table_name="issue_requests")
    op.drop_index("ix_issue_requests_status", table_name="issue_requests")
    op.drop_index("ix_issue_requests_creator_user_id", table_name="issue_requests")
    op.drop_table("issue_requests")
