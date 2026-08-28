from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class IssueRequestStatus(StrEnum):
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"


class DuplicateCheckStatus(StrEnum):
    NOT_CHECKED = "not_checked"
    CLEAR = "clear"
    POSSIBLE_DUPLICATE = "possible_duplicate"


class IssueRequest(Base):
    __tablename__ = "issue_requests"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    creator_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), index=True
    )
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    topic: Mapped[str] = mapped_column(String(80), index=True)
    scope: Mapped[str] = mapped_column(String(40), index=True)
    location: Mapped[str] = mapped_column(String(160))
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_note: Mapped[str] = mapped_column(Text, default="")
    duplicate_check_status: Mapped[DuplicateCheckStatus] = mapped_column(
        String(40), default=DuplicateCheckStatus.NOT_CHECKED.value, index=True
    )
    duplicate_filter_bits: Mapped[str | None] = mapped_column(String(128), nullable=True)
    possible_duplicate_issue_request_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    status: Mapped[IssueRequestStatus] = mapped_column(
        String(40), default=IssueRequestStatus.SUBMITTED.value, index=True
    )
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    assigned_reviewer_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
