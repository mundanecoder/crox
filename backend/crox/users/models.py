from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import DateTime, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class PlatformRole(StrEnum):
    NORMAL_USER = "normal_user"
    MODERATOR = "moderator"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    clerk_user_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    display_name: Mapped[str | None] = mapped_column(String, nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(length=1200), nullable=True)
    username: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    state: Mapped[str | None] = mapped_column(String, nullable=True)
    district: Mapped[str | None] = mapped_column(String, nullable=True)
    age_group: Mapped[str | None] = mapped_column(String, nullable=True)
    preferred_languages: Mapped[list[str]] = mapped_column(JSON, default=list)
    interest_topics: Mapped[list[str]] = mapped_column(JSON, default=list)
    participation_intent: Mapped[str | None] = mapped_column(String, nullable=True)
    help_note: Mapped[str | None] = mapped_column(String, nullable=True)
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    platform_role: Mapped[PlatformRole] = mapped_column(
        String, default=PlatformRole.NORMAL_USER.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
