"""add user profile privacy settings

Revision ID: 20260831_0023
Revises: 20260830_0022
Create Date: 2026-08-31 22:35:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260831_0023"
down_revision: str | Sequence[str] | None = "20260830_0022"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("username_updated_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "show_email_on_profile",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )
        batch_op.add_column(
            sa.Column(
                "show_location_on_profile",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            )
        )
        batch_op.add_column(
            sa.Column(
                "show_languages_on_profile",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            )
        )
        batch_op.add_column(
            sa.Column(
                "show_topics_on_profile",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            )
        )
        batch_op.add_column(
            sa.Column(
                "show_participation_intent_on_profile",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            )
        )
        batch_op.add_column(
            sa.Column(
                "show_help_note_on_profile",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("show_help_note_on_profile")
        batch_op.drop_column("show_participation_intent_on_profile")
        batch_op.drop_column("show_topics_on_profile")
        batch_op.drop_column("show_languages_on_profile")
        batch_op.drop_column("show_location_on_profile")
        batch_op.drop_column("show_email_on_profile")
        batch_op.drop_column("username_updated_at")
