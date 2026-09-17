"""add room type and intent

Revision ID: 20260917_0051
Revises: 20260915_0050
Create Date: 2026-09-17 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260917_0051"
down_revision: str | Sequence[str] | None = "20260915_0050"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "issue_requests",
        sa.Column("room_type", sa.String(length=40), nullable=False, server_default="issue"),
    )
    op.add_column(
        "issue_requests",
        sa.Column(
            "room_intent",
            sa.String(length=40),
            nullable=False,
            server_default="action_needed",
        ),
    )
    op.add_column(
        "issue_requests",
        sa.Column("pending_room_type", sa.String(length=40), nullable=True),
    )
    op.add_column(
        "issue_requests",
        sa.Column("pending_room_intent", sa.String(length=40), nullable=True),
    )
    op.create_index(
        op.f("ix_issue_requests_room_type"),
        "issue_requests",
        ["room_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_requests_room_intent"),
        "issue_requests",
        ["room_intent"],
        unique=False,
    )

    op.add_column(
        "issues",
        sa.Column("room_type", sa.String(length=40), nullable=False, server_default="issue"),
    )
    op.add_column(
        "issues",
        sa.Column(
            "room_intent",
            sa.String(length=40),
            nullable=False,
            server_default="action_needed",
        ),
    )
    op.create_index(op.f("ix_issues_room_type"), "issues", ["room_type"], unique=False)
    op.create_index(
        op.f("ix_issues_room_intent"),
        "issues",
        ["room_intent"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_issues_room_intent"), table_name="issues")
    op.drop_index(op.f("ix_issues_room_type"), table_name="issues")
    op.drop_column("issues", "room_intent")
    op.drop_column("issues", "room_type")

    op.drop_index(op.f("ix_issue_requests_room_intent"), table_name="issue_requests")
    op.drop_index(op.f("ix_issue_requests_room_type"), table_name="issue_requests")
    op.drop_column("issue_requests", "pending_room_intent")
    op.drop_column("issue_requests", "pending_room_type")
    op.drop_column("issue_requests", "room_intent")
    op.drop_column("issue_requests", "room_type")
