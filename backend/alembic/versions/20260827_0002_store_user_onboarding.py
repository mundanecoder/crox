"""store user onboarding

Revision ID: 20260827_0002
Revises: 20260827_0001
Create Date: 2026-08-27
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260827_0002"
down_revision: str | None = "20260827_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("username", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("state", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("district", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("age_group", sa.String(), nullable=True))
        batch_op.add_column(
            sa.Column("preferred_languages", sa.JSON(), nullable=True)
        )
        batch_op.add_column(sa.Column("interest_topics", sa.JSON(), nullable=True))
        batch_op.add_column(
            sa.Column("participation_intent", sa.String(), nullable=True)
        )
        batch_op.add_column(sa.Column("help_note", sa.String(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "onboarding_completed_at", sa.DateTime(timezone=True), nullable=True
            )
        )
        batch_op.create_unique_constraint("uq_users_username", ["username"])


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("uq_users_username", type_="unique")
        batch_op.drop_column("onboarding_completed_at")
        batch_op.drop_column("help_note")
        batch_op.drop_column("participation_intent")
        batch_op.drop_column("interest_topics")
        batch_op.drop_column("preferred_languages")
        batch_op.drop_column("age_group")
        batch_op.drop_column("district")
        batch_op.drop_column("state")
        batch_op.drop_column("username")
