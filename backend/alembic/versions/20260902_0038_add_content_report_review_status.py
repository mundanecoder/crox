"""add content report review status

Revision ID: 20260902_0038
Revises: 20260902_0037
Create Date: 2026-09-02 19:10:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260902_0038"
down_revision: str | Sequence[str] | None = "20260902_0037"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


REPORT_TABLES = (
    "issue_reports",
    "issue_comment_reports",
    "issue_video_update_reports",
)


def upgrade() -> None:
    for table in REPORT_TABLES:
        with op.batch_alter_table(table) as batch_op:
            batch_op.add_column(
                sa.Column(
                    "status",
                    sa.String(length=40),
                    server_default="pending_review",
                    nullable=False,
                )
            )
            batch_op.add_column(
                sa.Column("reviewed_by_user_id", sa.String(), nullable=True)
            )
            batch_op.add_column(sa.Column("review_reason", sa.Text(), nullable=True))
            batch_op.add_column(
                sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True)
            )
            batch_op.create_foreign_key(
                f"fk_{table}_reviewed_by_user_id_users",
                "users",
                ["reviewed_by_user_id"],
                ["id"],
            )
            batch_op.create_index(op.f(f"ix_{table}_status"), ["status"])
            batch_op.create_index(
                op.f(f"ix_{table}_reviewed_by_user_id"),
                ["reviewed_by_user_id"],
            )


def downgrade() -> None:
    for table in reversed(REPORT_TABLES):
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_index(op.f(f"ix_{table}_reviewed_by_user_id"))
            batch_op.drop_index(op.f(f"ix_{table}_status"))
            batch_op.drop_constraint(
                f"fk_{table}_reviewed_by_user_id_users",
                type_="foreignkey",
            )
            batch_op.drop_column("reviewed_at")
            batch_op.drop_column("review_reason")
            batch_op.drop_column("reviewed_by_user_id")
            batch_op.drop_column("status")
