"""add issue ownership and room policies

Revision ID: 20260913_0049
Revises: 20260912_0048
Create Date: 2026-09-13 11:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "20260913_0049"
down_revision: str | Sequence[str] | None = "20260912_0048"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for table_name in ("issue_requests", "issues"):
        op.add_column(
            table_name,
            sa.Column(
                "ownership_mode",
                sa.String(length=40),
                nullable=False,
                server_default="public_issue",
            ),
        )
        op.add_column(
            table_name,
            sa.Column(
                "comments_policy",
                sa.String(length=40),
                nullable=False,
                server_default="public_open",
            ),
        )
        op.add_column(
            table_name,
            sa.Column(
                "evidence_policy",
                sa.String(length=40),
                nullable=False,
                server_default="approved_contributors",
            ),
        )
        op.add_column(
            table_name,
            sa.Column(
                "clips_policy",
                sa.String(length=40),
                nullable=False,
                server_default="approved_contributors",
            ),
        )
        op.add_column(
            table_name,
            sa.Column(
                "creator_identity_policy",
                sa.String(length=40),
                nullable=False,
                server_default="show_creator",
            ),
        )
        op.create_index(
            f"ix_{table_name}_ownership_mode",
            table_name,
            ["ownership_mode"],
            unique=False,
        )

    for column_name in (
        "pending_ownership_mode",
        "pending_comments_policy",
        "pending_evidence_policy",
        "pending_clips_policy",
        "pending_creator_identity_policy",
    ):
        op.add_column(
            "issue_requests",
            sa.Column(column_name, sa.String(length=40), nullable=True),
        )


def downgrade() -> None:
    for column_name in (
        "pending_creator_identity_policy",
        "pending_clips_policy",
        "pending_evidence_policy",
        "pending_comments_policy",
        "pending_ownership_mode",
    ):
        op.drop_column("issue_requests", column_name)

    for table_name in ("issues", "issue_requests"):
        op.drop_index(f"ix_{table_name}_ownership_mode", table_name=table_name)
        for column_name in (
            "creator_identity_policy",
            "clips_policy",
            "evidence_policy",
            "comments_policy",
            "ownership_mode",
        ):
            op.drop_column(table_name, column_name)
