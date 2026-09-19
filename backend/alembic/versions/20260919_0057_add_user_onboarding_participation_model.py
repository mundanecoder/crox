"""add user onboarding participation model

Revision ID: 20260919_0057
Revises: 20260919_0056
Create Date: 2026-09-19 19:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260919_0057"
down_revision: str | Sequence[str] | None = "20260919_0056"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "participation_intents",
                sa.JSON(),
                nullable=False,
                server_default="[]",
            )
        )
        batch_op.add_column(sa.Column("profession", sa.String(length=120), nullable=True))

    op.execute(
        """
        UPDATE users
        SET participation_intents = '[]'
        WHERE participation_intents IS NULL
        """
    )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("profession")
        batch_op.drop_column("participation_intents")
