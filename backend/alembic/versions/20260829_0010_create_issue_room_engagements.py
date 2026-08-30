"""create issue room engagements

Revision ID: 20260829_0010
Revises: 20260829_0009
Create Date: 2026-08-29
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260829_0010"
down_revision: str | None = "20260829_0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "issues",
        sa.Column("watcher_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "issues",
        sa.Column("affected_count", sa.Integer(), server_default="0", nullable=False),
    )

    op.create_table(
        "issue_room_watches",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("issue_id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("issue_id", "user_id", name="uq_issue_room_watches_issue_user"),
    )
    op.create_index("ix_issue_room_watches_issue_id", "issue_room_watches", ["issue_id"])
    op.create_index("ix_issue_room_watches_user_id", "issue_room_watches", ["user_id"])
    op.create_index("ix_issue_room_watches_created_at", "issue_room_watches", ["created_at"])

    op.create_table(
        "issue_room_affected_markers",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("issue_id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "issue_id",
            "user_id",
            name="uq_issue_room_affected_markers_issue_user",
        ),
    )
    op.create_index(
        "ix_issue_room_affected_markers_issue_id",
        "issue_room_affected_markers",
        ["issue_id"],
    )
    op.create_index(
        "ix_issue_room_affected_markers_user_id",
        "issue_room_affected_markers",
        ["user_id"],
    )
    op.create_index(
        "ix_issue_room_affected_markers_created_at",
        "issue_room_affected_markers",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_issue_room_affected_markers_created_at",
        table_name="issue_room_affected_markers",
    )
    op.drop_index(
        "ix_issue_room_affected_markers_user_id",
        table_name="issue_room_affected_markers",
    )
    op.drop_index(
        "ix_issue_room_affected_markers_issue_id",
        table_name="issue_room_affected_markers",
    )
    op.drop_table("issue_room_affected_markers")
    op.drop_index("ix_issue_room_watches_created_at", table_name="issue_room_watches")
    op.drop_index("ix_issue_room_watches_user_id", table_name="issue_room_watches")
    op.drop_index("ix_issue_room_watches_issue_id", table_name="issue_room_watches")
    op.drop_table("issue_room_watches")
    op.drop_column("issues", "affected_count")
    op.drop_column("issues", "watcher_count")
