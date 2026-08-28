"""add issue duplicate prescreen

Revision ID: 20260827_0006
Revises: 20260827_0005
Create Date: 2026-08-27
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260827_0006"
down_revision: str | None = "20260827_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "issue_requests",
        sa.Column(
            "duplicate_check_status",
            sa.String(length=40),
            nullable=False,
            server_default="not_checked",
        ),
    )
    op.add_column(
        "issue_requests",
        sa.Column("duplicate_filter_bits", sa.String(length=128), nullable=True),
    )
    op.add_column(
        "issue_requests",
        sa.Column("possible_duplicate_issue_request_id", sa.String(), nullable=True),
    )
    op.create_index(
        "ix_issue_requests_duplicate_check_status",
        "issue_requests",
        ["duplicate_check_status"],
    )
    op.create_index(
        "ix_issue_requests_possible_duplicate_issue_request_id",
        "issue_requests",
        ["possible_duplicate_issue_request_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_issue_requests_possible_duplicate_issue_request_id",
        table_name="issue_requests",
    )
    op.drop_index(
        "ix_issue_requests_duplicate_check_status",
        table_name="issue_requests",
    )
    op.drop_column("issue_requests", "possible_duplicate_issue_request_id")
    op.drop_column("issue_requests", "duplicate_filter_bits")
    op.drop_column("issue_requests", "duplicate_check_status")
