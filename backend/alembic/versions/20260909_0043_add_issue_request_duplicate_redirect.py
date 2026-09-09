"""add issue request duplicate redirect

Revision ID: 20260909_0043
Revises: 20260908_0042
Create Date: 2026-09-09 14:50:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260909_0043"
down_revision: str | Sequence[str] | None = "20260908_0042"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_requests") as batch_op:
        batch_op.add_column(
            sa.Column("duplicate_of_issue_id", sa.String(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("duplicate_redirected_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.create_index(
            "ix_issue_requests_duplicate_of_issue_id",
            ["duplicate_of_issue_id"],
            unique=False,
        )
        batch_op.create_foreign_key(
            "fk_issue_requests_duplicate_of_issue_id_issues",
            "issues",
            ["duplicate_of_issue_id"],
            ["id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("issue_requests") as batch_op:
        batch_op.drop_constraint(
            "fk_issue_requests_duplicate_of_issue_id_issues",
            type_="foreignkey",
        )
        batch_op.drop_index("ix_issue_requests_duplicate_of_issue_id")
        batch_op.drop_column("duplicate_redirected_at")
        batch_op.drop_column("duplicate_of_issue_id")
