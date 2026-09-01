"""add comment request idempotency

Revision ID: 20260901_0034
Revises: 20260901_0033
Create Date: 2026-09-01 04:00:00.000000
"""

from collections.abc import Sequence
from hashlib import sha256

from alembic import op
import sqlalchemy as sa


revision: str = "20260901_0034"
down_revision: str | Sequence[str] | None = "20260901_0033"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_comments") as batch_op:
        batch_op.add_column(sa.Column("idempotency_key", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("request_fingerprint", sa.String(length=64), nullable=True))
        batch_op.create_unique_constraint(
            "uq_issue_comments_author_idempotency",
            ["author_user_id", "idempotency_key"],
        )

    connection = op.get_bind()
    comments = sa.table(
        "issue_comments",
        sa.column("id", sa.String()),
        sa.column("idempotency_key", sa.String(length=100)),
        sa.column("request_fingerprint", sa.String(length=64)),
    )
    for comment_id in connection.execute(sa.select(comments.c.id)).scalars():
        digest = sha256(comment_id.encode()).hexdigest()
        connection.execute(
            comments.update()
            .where(comments.c.id == comment_id)
            .values(
                idempotency_key=f"legacy-{digest}",
                request_fingerprint=digest,
            )
        )
    with op.batch_alter_table("issue_comments") as batch_op:
        batch_op.alter_column("idempotency_key", existing_type=sa.String(length=100), nullable=False)
        batch_op.alter_column("request_fingerprint", existing_type=sa.String(length=64), nullable=False)


def downgrade() -> None:
    with op.batch_alter_table("issue_comments") as batch_op:
        batch_op.drop_constraint("uq_issue_comments_author_idempotency", type_="unique")
        batch_op.drop_column("request_fingerprint")
        batch_op.drop_column("idempotency_key")