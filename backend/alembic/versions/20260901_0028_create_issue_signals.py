"""create issue signals

Revision ID: 20260901_0028
Revises: 20260831_0027
Create Date: 2026-09-01 00:10:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260901_0028"
down_revision: str | Sequence[str] | None = "20260831_0027"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "issues",
        sa.Column("signal_window_ends_at", sa.DateTime(timezone=True), nullable=True),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "UPDATE issues SET signal_window_ends_at = created_at + interval '24 hours' "
            "WHERE signal_window_ends_at IS NULL"
        )
    else:
        op.execute(
            "UPDATE issues SET signal_window_ends_at = datetime(created_at, '+24 hours') "
            "WHERE signal_window_ends_at IS NULL"
        )
    op.create_index(
        op.f("ix_issues_signal_window_ends_at"),
        "issues",
        ["signal_window_ends_at"],
        unique=False,
    )
    op.create_table(
        "issue_signals",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("issue_id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("signal_type", sa.String(length=80), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("issue_id", "user_id", name="uq_issue_signals_issue_user"),
    )
    op.create_index(
        op.f("ix_issue_signals_issue_id"),
        "issue_signals",
        ["issue_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_signals_user_id"),
        "issue_signals",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_signals_signal_type"),
        "issue_signals",
        ["signal_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_signals_created_at"),
        "issue_signals",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_issue_signals_created_at"), table_name="issue_signals")
    op.drop_index(op.f("ix_issue_signals_signal_type"), table_name="issue_signals")
    op.drop_index(op.f("ix_issue_signals_user_id"), table_name="issue_signals")
    op.drop_index(op.f("ix_issue_signals_issue_id"), table_name="issue_signals")
    op.drop_table("issue_signals")
    op.drop_index(op.f("ix_issues_signal_window_ends_at"), table_name="issues")
    op.drop_column("issues", "signal_window_ends_at")
