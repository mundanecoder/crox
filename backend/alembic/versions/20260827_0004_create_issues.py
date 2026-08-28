"""create issues

Revision ID: 20260827_0004
Revises: 20260827_0003
Create Date: 2026-08-27
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260827_0004"
down_revision: str | None = "20260827_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issues",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("source_issue_request_id", sa.String(), nullable=True),
        sa.Column("creator_user_id", sa.String(), nullable=False),
        sa.Column("approved_by_user_id", sa.String(), nullable=True),
        sa.Column("slug", sa.String(length=180), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("topic", sa.String(length=80), nullable=False),
        sa.Column("scope", sa.String(length=40), nullable=False),
        sa.Column("location", sa.String(length=160), nullable=False),
        sa.Column("evidence_note", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["approved_by_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["creator_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["source_issue_request_id"], ["issue_requests.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_issue_request_id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_issues_approved_by_user_id", "issues", ["approved_by_user_id"])
    op.create_index("ix_issues_created_at", "issues", ["created_at"])
    op.create_index("ix_issues_creator_user_id", "issues", ["creator_user_id"])
    op.create_index("ix_issues_scope", "issues", ["scope"])
    op.create_index("ix_issues_slug", "issues", ["slug"])
    op.create_index(
        "ix_issues_source_issue_request_id", "issues", ["source_issue_request_id"]
    )
    op.create_index("ix_issues_status", "issues", ["status"])
    op.create_index("ix_issues_topic", "issues", ["topic"])


def downgrade() -> None:
    op.drop_index("ix_issues_topic", table_name="issues")
    op.drop_index("ix_issues_status", table_name="issues")
    op.drop_index("ix_issues_source_issue_request_id", table_name="issues")
    op.drop_index("ix_issues_slug", table_name="issues")
    op.drop_index("ix_issues_scope", table_name="issues")
    op.drop_index("ix_issues_creator_user_id", table_name="issues")
    op.drop_index("ix_issues_created_at", table_name="issues")
    op.drop_index("ix_issues_approved_by_user_id", table_name="issues")
    op.drop_table("issues")
