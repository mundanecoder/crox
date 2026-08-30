"""create issue challenges

Revision ID: 20260830_0017
Revises: 20260830_0016
Create Date: 2026-08-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260830_0017"
down_revision: str | None = "20260830_0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issue_challenges",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("issue_id", sa.String(), nullable=False),
        sa.Column("challenger_user_id", sa.String(), nullable=False),
        sa.Column("reason", sa.String(length=80), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("evidence_note", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=40),
            nullable=False,
            server_default="pending_review",
        ),
        sa.Column("reviewed_by_user_id", sa.String(), nullable=True),
        sa.Column("review_reason", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenger_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"]),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_issue_challenges_challenger_user_id", "issue_challenges", ["challenger_user_id"])
    op.create_index("ix_issue_challenges_created_at", "issue_challenges", ["created_at"])
    op.create_index("ix_issue_challenges_issue_id", "issue_challenges", ["issue_id"])
    op.create_index("ix_issue_challenges_reason", "issue_challenges", ["reason"])
    op.create_index(
        "ix_issue_challenges_reviewed_by_user_id",
        "issue_challenges",
        ["reviewed_by_user_id"],
    )
    op.create_index("ix_issue_challenges_status", "issue_challenges", ["status"])


def downgrade() -> None:
    op.drop_index("ix_issue_challenges_status", table_name="issue_challenges")
    op.drop_index(
        "ix_issue_challenges_reviewed_by_user_id",
        table_name="issue_challenges",
    )
    op.drop_index("ix_issue_challenges_reason", table_name="issue_challenges")
    op.drop_index("ix_issue_challenges_issue_id", table_name="issue_challenges")
    op.drop_index("ix_issue_challenges_created_at", table_name="issue_challenges")
    op.drop_index(
        "ix_issue_challenges_challenger_user_id",
        table_name="issue_challenges",
    )
    op.drop_table("issue_challenges")
