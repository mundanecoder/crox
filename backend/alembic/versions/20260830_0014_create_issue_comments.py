"""create issue comments

Revision ID: 20260830_0014
Revises: 20260830_0013
Create Date: 2026-08-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260830_0014"
down_revision: str | None = "20260830_0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issue_comments",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("issue_id", sa.String(), nullable=False),
        sa.Column("author_user_id", sa.String(), nullable=False),
        sa.Column("parent_comment_id", sa.String(), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=40),
            nullable=False,
            server_default="pending_review",
        ),
        sa.Column("support_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reviewed_by_user_id", sa.String(), nullable=True),
        sa.Column("review_reason", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["author_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"]),
        sa.ForeignKeyConstraint(["parent_comment_id"], ["issue_comments.id"]),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_issue_comments_author_user_id", "issue_comments", ["author_user_id"])
    op.create_index("ix_issue_comments_created_at", "issue_comments", ["created_at"])
    op.create_index("ix_issue_comments_issue_id", "issue_comments", ["issue_id"])
    op.create_index("ix_issue_comments_parent_comment_id", "issue_comments", ["parent_comment_id"])
    op.create_index(
        "ix_issue_comments_reviewed_by_user_id",
        "issue_comments",
        ["reviewed_by_user_id"],
    )
    op.create_index("ix_issue_comments_status", "issue_comments", ["status"])


def downgrade() -> None:
    op.drop_index("ix_issue_comments_status", table_name="issue_comments")
    op.drop_index("ix_issue_comments_reviewed_by_user_id", table_name="issue_comments")
    op.drop_index("ix_issue_comments_parent_comment_id", table_name="issue_comments")
    op.drop_index("ix_issue_comments_issue_id", table_name="issue_comments")
    op.drop_index("ix_issue_comments_created_at", table_name="issue_comments")
    op.drop_index("ix_issue_comments_author_user_id", table_name="issue_comments")
    op.drop_table("issue_comments")
