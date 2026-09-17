from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class IssueRequestStatus(StrEnum):
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    DUPLICATE_REDIRECTED = "duplicate_redirected"


class DuplicateCheckStatus(StrEnum):
    NOT_CHECKED = "not_checked"
    CLEAR = "clear"
    POSSIBLE_DUPLICATE = "possible_duplicate"


class IssueRequestType(StrEnum):
    SERVICE_FAILURE = "service_failure"
    PUBLIC_SAFETY_RISK = "public_safety_risk"
    CORRUPTION_OR_FUND_MISUSE = "corruption_or_fund_misuse"
    ENVIRONMENTAL_HARM = "environmental_harm"
    RIGHTS_VIOLATION = "rights_violation"
    INFRASTRUCTURE_DAMAGE = "infrastructure_damage"
    ADMINISTRATIVE_NEGLECT = "administrative_neglect"
    EMERGENCY_RESPONSE_FAILURE = "emergency_response_failure"
    PUBLIC_HEALTH_RISK = "public_health_risk"
    OTHER = "other"


class RoomType(StrEnum):
    ISSUE = "issue"
    POLICY = "policy"
    BILL = "bill"
    PUBLIC_TOPIC = "public_topic"
    PERSONAL_CASE = "personal_case"
    INSTITUTION_WATCH = "institution_watch"
    EXPLAINER = "explainer"
    EVENT = "event"


class RoomIntent(StrEnum):
    ACTION_NEEDED = "action_needed"
    DISCUSSION_ONLY = "discussion_only"
    FACT_CHECKING = "fact_checking"
    PUBLIC_AWARENESS = "public_awareness"
    POLICY_UNDERSTANDING = "policy_understanding"
    PERSONAL_SUPPORT = "personal_support"
    MONITORING = "monitoring"


class IssueUrgencyLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EMERGENCY = "emergency"


class IssueOwnershipMode(StrEnum):
    PUBLIC_ISSUE = "public_issue"
    PERSONAL_ISSUE = "personal_issue"


class IssueCommentPolicy(StrEnum):
    DISABLED = "disabled"
    MODERATORS_ONLY = "moderators_only"
    APPROVED_CONTRIBUTORS = "approved_contributors"
    PUBLIC_AFTER_MODERATION = "public_after_moderation"
    PUBLIC_OPEN = "public_open"


class IssueEvidencePolicy(StrEnum):
    DISABLED = "disabled"
    OWNER_ONLY = "owner_only"
    MODERATORS_ONLY = "moderators_only"
    APPROVED_CONTRIBUTORS = "approved_contributors"
    PUBLIC_AFTER_MODERATION = "public_after_moderation"


class IssueClipPolicy(StrEnum):
    DISABLED = "disabled"
    MODERATORS_ONLY = "moderators_only"
    APPROVED_CONTRIBUTORS = "approved_contributors"
    PUBLIC_AFTER_MODERATION = "public_after_moderation"


class IssueCreatorIdentityPolicy(StrEnum):
    SHOW_CREATOR = "show_creator"
    HIDE_CREATOR_PUBLICLY = "hide_creator_publicly"
    MODERATORS_ONLY = "moderators_only"


class IssueRequestAttachmentType(StrEnum):
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    OTHER = "other"


class IssueRequestAttachmentStatus(StrEnum):
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"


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
    room_type: Mapped[RoomType] = mapped_column(
        String(40), default=RoomType.ISSUE.value, index=True
    )
    room_intent: Mapped[RoomIntent] = mapped_column(
        String(40), default=RoomIntent.ACTION_NEEDED.value, index=True
    )
    issue_type: Mapped[IssueRequestType | None] = mapped_column(
        String(80), nullable=True, index=True
    )
    short_summary: Mapped[str | None] = mapped_column(String(220), nullable=True)
    urgency_level: Mapped[IssueUrgencyLevel | None] = mapped_column(
        String(40), nullable=True, index=True
    )
    why_now: Mapped[str | None] = mapped_column(Text, nullable=True)
    public_interest_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    ownership_mode: Mapped[IssueOwnershipMode] = mapped_column(
        String(40), default=IssueOwnershipMode.PUBLIC_ISSUE.value, index=True
    )
    comments_policy: Mapped[IssueCommentPolicy] = mapped_column(
        String(40), default=IssueCommentPolicy.PUBLIC_OPEN.value
    )
    evidence_policy: Mapped[IssueEvidencePolicy] = mapped_column(
        String(40), default=IssueEvidencePolicy.APPROVED_CONTRIBUTORS.value
    )
    clips_policy: Mapped[IssueClipPolicy] = mapped_column(
        String(40), default=IssueClipPolicy.APPROVED_CONTRIBUTORS.value
    )
    creator_identity_policy: Mapped[IssueCreatorIdentityPolicy] = mapped_column(
        String(40), default=IssueCreatorIdentityPolicy.SHOW_CREATOR.value
    )
    affected_groups: Mapped[list[str]] = mapped_column(JSON, default=list)
    affected_scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    impact_started_at: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False)
    responsible_parties: Mapped[list[str]] = mapped_column(JSON, default=list)
    prior_complaint_reference: Mapped[str | None] = mapped_column(
        String(220), nullable=True
    )
    official_document_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    desired_outcomes: Mapped[list[str]] = mapped_column(JSON, default=list)
    first_public_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    supporting_links: Mapped[list[str]] = mapped_column(JSON, default=list)
    scope: Mapped[str] = mapped_column(String(40), index=True)
    state: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    district: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    location: Mapped[str] = mapped_column(String(160))
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_note: Mapped[str] = mapped_column(Text, default="")
    show_creator_name: Mapped[bool] = mapped_column(Boolean, default=False)
    requested_help_types: Mapped[list[str]] = mapped_column(JSON, default=list)
    approved_help_types: Mapped[list[str]] = mapped_column(JSON, default=list)
    duplicate_check_status: Mapped[DuplicateCheckStatus] = mapped_column(
        String(40), default=DuplicateCheckStatus.NOT_CHECKED.value, index=True
    )
    duplicate_filter_bits: Mapped[str | None] = mapped_column(String(128), nullable=True)
    possible_duplicate_issue_request_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    duplicate_of_issue_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("issues.id"), nullable=True, index=True
    )
    duplicate_redirected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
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
    pending_title: Mapped[str | None] = mapped_column(String(160), nullable=True)
    pending_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    pending_topic: Mapped[str | None] = mapped_column(String(80), nullable=True)
    pending_room_type: Mapped[RoomType | None] = mapped_column(
        String(40), nullable=True
    )
    pending_room_intent: Mapped[RoomIntent | None] = mapped_column(
        String(40), nullable=True
    )
    pending_issue_type: Mapped[IssueRequestType | None] = mapped_column(
        String(80), nullable=True
    )
    pending_short_summary: Mapped[str | None] = mapped_column(
        String(220), nullable=True
    )
    pending_urgency_level: Mapped[IssueUrgencyLevel | None] = mapped_column(
        String(40), nullable=True
    )
    pending_why_now: Mapped[str | None] = mapped_column(Text, nullable=True)
    pending_public_interest_reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    pending_ownership_mode: Mapped[IssueOwnershipMode | None] = mapped_column(
        String(40), nullable=True
    )
    pending_comments_policy: Mapped[IssueCommentPolicy | None] = mapped_column(
        String(40), nullable=True
    )
    pending_evidence_policy: Mapped[IssueEvidencePolicy | None] = mapped_column(
        String(40), nullable=True
    )
    pending_clips_policy: Mapped[IssueClipPolicy | None] = mapped_column(
        String(40), nullable=True
    )
    pending_creator_identity_policy: Mapped[
        IssueCreatorIdentityPolicy | None
    ] = mapped_column(String(40), nullable=True)
    pending_affected_groups: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )
    pending_affected_scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    pending_impact_started_at: Mapped[str | None] = mapped_column(
        String(120), nullable=True
    )
    pending_is_recurring: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    pending_responsible_parties: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )
    pending_prior_complaint_reference: Mapped[str | None] = mapped_column(
        String(220), nullable=True
    )
    pending_official_document_note: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    pending_desired_outcomes: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )
    pending_first_public_action: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    pending_supporting_links: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )
    pending_scope: Mapped[str | None] = mapped_column(String(40), nullable=True)
    pending_state: Mapped[str | None] = mapped_column(String(80), nullable=True)
    pending_district: Mapped[str | None] = mapped_column(String(80), nullable=True)
    pending_location: Mapped[str | None] = mapped_column(String(160), nullable=True)
    pending_latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    pending_longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    pending_evidence_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    pending_show_creator_name: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    pending_requested_help_types: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )
    pending_duplicate_check_status: Mapped[DuplicateCheckStatus | None] = mapped_column(
        String(40), nullable=True
    )
    pending_duplicate_filter_bits: Mapped[str | None] = mapped_column(
        String(128), nullable=True
    )
    pending_possible_duplicate_issue_request_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    pending_update_created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class IssueRequestAttachment(Base):
    __tablename__ = "issue_request_attachments"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_request_id: Mapped[str] = mapped_column(
        String, ForeignKey("issue_requests.id"), index=True
    )
    uploader_user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    attachment_type: Mapped[IssueRequestAttachmentType] = mapped_column(String(40), index=True)
    file_name: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(160))
    size_bytes: Mapped[int] = mapped_column(Integer)
    storage_key: Mapped[str] = mapped_column(String(512), unique=True, index=True)
    support_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[IssueRequestAttachmentStatus] = mapped_column(
        String(40), default=IssueRequestAttachmentStatus.SUBMITTED.value, index=True
    )
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
