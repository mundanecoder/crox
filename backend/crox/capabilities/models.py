from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class UserCapability(StrEnum):
    ISSUE_VIDEO_CREATE = "issue_video:create"


class CapabilityScopeType(StrEnum):
    GLOBAL = "global"
    STATE = "state"
    DISTRICT = "district"
    ISSUE = "issue"


class UserCapabilityGrant(Base):
    __tablename__ = "user_capability_grants"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    capability: Mapped[str] = mapped_column(String(80), index=True)
    scope_type: Mapped[str] = mapped_column(
        String(40), default=CapabilityScopeType.GLOBAL.value, index=True
    )
    state: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    district: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    issue_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("issues.id"), nullable=True, index=True
    )
    granted_by_admin_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), index=True
    )
    reason: Mapped[str] = mapped_column(Text, default="")
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    revoked_by_admin_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    revoke_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
