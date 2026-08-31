"""create profile follows

Revision ID: 20260831_0026
Revises: 20260831_0025
Create Date: 2026-08-31 23:40:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260831_0026"
down_revision: str | Sequence[str] | None = "20260831_0025"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "profile_follows",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("follower_user_id", sa.String(), nullable=False),
        sa.Column("followed_user_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["followed_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["follower_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "follower_user_id",
            "followed_user_id",
            name="uq_profile_follow_pair",
        ),
    )
    op.create_index(
        op.f("ix_profile_follows_follower_user_id"),
        "profile_follows",
        ["follower_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_profile_follows_followed_user_id"),
        "profile_follows",
        ["followed_user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_profile_follows_followed_user_id"), table_name="profile_follows"
    )
    op.drop_index(
        op.f("ix_profile_follows_follower_user_id"), table_name="profile_follows"
    )
    op.drop_table("profile_follows")
