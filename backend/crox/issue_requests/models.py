from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class IssueRequestStatus(StrEnum):
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    DUPLICATE_REDIRECTED = "duplicate_redirected"


class IssueRequestRetentionStatus(StrEnum):
    ACTIVE = "active"
    TOMBSTONED = "tombstoned"


class IssueRequestTombstoneReason(StrEnum):
    REQUESTER_DELETED = "requester_deleted"
    ADMIN_REMOVED = "admin_removed"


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


class IssueRequestEvidenceType(StrEnum):
    OFFICIAL_DOCUMENT = "official_document"
    GOVERNMENT_LINK = "government_link"
    NEWS_ARTICLE = "news_article"
    PHOTO = "photo"
    VIDEO = "video"
    USER_STATEMENT = "user_statement"
    COMPLAINT_REFERENCE = "complaint_reference"
    COURT_ORDER = "court_order"
    NOTICE = "notice"
    RECEIPT = "receipt"
    OTHER = "other"


class IssueRequestAttachmentStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    HIDDEN = "hidden"
    REMOVAL_REQUESTED = "removal_requested"
    REMOVED = "removed"
    CANCELLED = "cancelled"


class IssueRequestAttachmentVisibility(StrEnum):
    PRIVATE = "private"
    PUBLIC = "public"
    HIDDEN = "hidden"


class IssueRequestEvidenceReasonCode(StrEnum):
    PRIVACY_RISK = "privacy_risk"
    PERSONAL_INFORMATION = "personal_information"
    WRONG_DOCUMENT = "wrong_document"
    DUPLICATE_EVIDENCE = "duplicate_evidence"
    MISLEADING_CONTEXT = "misleading_context"
    COPYRIGHT_COMPLAINT = "copyright_complaint"
    ILLEGAL_CONTENT = "illegal_content"
    ABUSIVE_CONTENT = "abusive_content"
    IRRELEVANT_EVIDENCE = "irrelevant_evidence"
    FABRICATED_OR_UNVERIFIABLE = "fabricated_or_unverifiable"
    SAFETY_RISK = "safety_risk"
    USER_REQUESTED_REMOVAL = "user_requested_removal"


class IssueRequestStorageCleanupStatus(StrEnum):
    PENDING = "pending"
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    FAILED = "failed"


class IssueRequestAttachmentEventType(StrEnum):
    EVIDENCE_UPLOADED = "evidence_uploaded"
    EVIDENCE_TYPE_UPDATED = "evidence_type_updated"
    EVIDENCE_DELETED_BEFORE_REVIEW = "evidence_deleted_before_review"
    EVIDENCE_REPLACEMENT_CREATED = "evidence_replacement_created"
    EVIDENCE_APPROVED = "evidence_approved"
    EVIDENCE_REJECTED = "evidence_rejected"
    EVIDENCE_HIDDEN = "evidence_hidden"
    EVIDENCE_REMOVAL_REQUESTED = "evidence_removal_requested"
    EVIDENCE_REMOVAL_DENIED = "evidence_removal_denied"
    EVIDENCE_RESTORED = "evidence_restored"
    EVIDENCE_REMOVED = "evidence_removed"
    EVIDENCE_EMERGENCY_HIDDEN = "evidence_emergency_hidden"
    EVIDENCE_FORCE_REMOVED = "evidence_force_removed"


def visibility_for_attachment_status(
    status: IssueRequestAttachmentStatus,
) -> IssueRequestAttachmentVisibility:
    if status == IssueRequestAttachmentStatus.APPROVED:
        return IssueRequestAttachmentVisibility.PUBLIC
    if status in {
        IssueRequestAttachmentStatus.HIDDEN,
        IssueRequestAttachmentStatus.REMOVED,
        IssueRequestAttachmentStatus.CANCELLED,
    }:
        return IssueRequestAttachmentVisibility.HIDDEN
    return IssueRequestAttachmentVisibility.PRIVATE


def is_valid_attachment_state(
    *,
    status: IssueRequestAttachmentStatus | str,
    visibility: IssueRequestAttachmentVisibility | str,
) -> bool:
    status_value = IssueRequestAttachmentStatus(status)
    visibility_value = IssueRequestAttachmentVisibility(visibility)

    if status_value == IssueRequestAttachmentStatus.PENDING_REVIEW:
        return visibility_value == IssueRequestAttachmentVisibility.PRIVATE
    if status_value == IssueRequestAttachmentStatus.APPROVED:
        return visibility_value == IssueRequestAttachmentVisibility.PUBLIC
    if status_value == IssueRequestAttachmentStatus.REJECTED:
        return visibility_value == IssueRequestAttachmentVisibility.PRIVATE
    if status_value == IssueRequestAttachmentStatus.HIDDEN:
        return visibility_value == IssueRequestAttachmentVisibility.HIDDEN
    if status_value == IssueRequestAttachmentStatus.REMOVAL_REQUESTED:
        return visibility_value in {
            IssueRequestAttachmentVisibility.PUBLIC,
            IssueRequestAttachmentVisibility.HIDDEN,
        }
    if status_value == IssueRequestAttachmentStatus.REMOVED:
        return visibility_value == IssueRequestAttachmentVisibility.HIDDEN
    if status_value == IssueRequestAttachmentStatus.CANCELLED:
        return visibility_value == IssueRequestAttachmentVisibility.HIDDEN
    return False


class IssueRequest(Base):
    __tablename__ = "issue_requests"
    __table_args__ = (
        CheckConstraint(
            "retention_status IN ('active', 'tombstoned')",
            name="ck_issue_requests_retention_status",
        ),
        CheckConstraint(
            "tombstone_reason IS NULL OR tombstone_reason IN "
            "('requester_deleted', 'admin_removed')",
            name="ck_issue_requests_tombstone_reason",
        ),
    )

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
    retention_status: Mapped[IssueRequestRetentionStatus] = mapped_column(
        String(40), default=IssueRequestRetentionStatus.ACTIVE.value, index=True
    )
    tombstoned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    tombstoned_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True
    )
    tombstone_actor_role: Mapped[str | None] = mapped_column(String(80), nullable=True)
    tombstone_reason: Mapped[IssueRequestTombstoneReason | None] = mapped_column(
        String(80), nullable=True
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
    __table_args__ = (
        CheckConstraint(
            "evidence_type IN ("
            "'official_document', "
            "'government_link', "
            "'news_article', "
            "'photo', "
            "'video', "
            "'user_statement', "
            "'complaint_reference', "
            "'court_order', "
            "'notice', "
            "'receipt', "
            "'other'"
            ")",
            name="ck_issue_request_attachments_evidence_type",
        ),
        CheckConstraint(
            "storage_cleanup_status IN ('pending', 'scheduled', 'completed', 'failed')",
            name="ck_issue_request_attachments_storage_cleanup_status",
        ),
        CheckConstraint(
            "removal_reason_code IS NULL OR removal_reason_code IN ("
            "'privacy_risk', "
            "'personal_information', "
            "'wrong_document', "
            "'duplicate_evidence', "
            "'misleading_context', "
            "'copyright_complaint', "
            "'illegal_content', "
            "'abusive_content', "
            "'irrelevant_evidence', "
            "'fabricated_or_unverifiable', "
            "'safety_risk', "
            "'user_requested_removal'"
            ")",
            name="ck_issue_request_attachments_removal_reason_code",
        ),
        CheckConstraint(
            "("
            "status = 'pending_review' AND visibility = 'private'"
            ") OR ("
            "status = 'approved' AND visibility = 'public'"
            ") OR ("
            "status = 'rejected' AND visibility = 'private'"
            ") OR ("
            "status = 'hidden' AND visibility = 'hidden'"
            ") OR ("
            "status = 'removal_requested' AND visibility IN ('public', 'hidden')"
            ") OR ("
            "status = 'removed' AND visibility = 'hidden'"
            ") OR ("
            "status = 'cancelled' AND visibility = 'hidden'"
            ")",
            name="ck_issue_request_attachments_status_visibility",
        ),
    )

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
    replaces_evidence_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    evidence_type: Mapped[IssueRequestEvidenceType] = mapped_column(
        String(40), default=IssueRequestEvidenceType.OTHER.value, index=True
    )
    support_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[IssueRequestAttachmentStatus] = mapped_column(
        String(40), default=IssueRequestAttachmentStatus.PENDING_REVIEW.value, index=True
    )
    visibility: Mapped[IssueRequestAttachmentVisibility] = mapped_column(
        String(40),
        default=IssueRequestAttachmentVisibility.PRIVATE.value,
        index=True,
    )
    storage_cleanup_status: Mapped[IssueRequestStorageCleanupStatus] = mapped_column(
        String(40),
        default=IssueRequestStorageCleanupStatus.PENDING.value,
        index=True,
    )
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    removal_reason_code: Mapped[IssueRequestEvidenceReasonCode | None] = mapped_column(
        String(80), nullable=True, index=True
    )
    removed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    removed_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    internal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    public_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )


class IssueRequestAttachmentEvent(Base):
    __tablename__ = "issue_request_attachment_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ("
            "'evidence_uploaded', "
            "'evidence_type_updated', "
            "'evidence_deleted_before_review', "
            "'evidence_replacement_created', "
            "'evidence_approved', "
            "'evidence_rejected', "
            "'evidence_hidden', "
            "'evidence_removal_requested', "
            "'evidence_removal_denied', "
            "'evidence_restored', "
            "'evidence_removed', "
            "'evidence_emergency_hidden', "
            "'evidence_force_removed'"
            ")",
            name="ck_issue_request_attachment_events_event_type",
        ),
        CheckConstraint(
            "reason_code IS NULL OR reason_code IN ("
            "'privacy_risk', "
            "'personal_information', "
            "'wrong_document', "
            "'duplicate_evidence', "
            "'misleading_context', "
            "'copyright_complaint', "
            "'illegal_content', "
            "'abusive_content', "
            "'irrelevant_evidence', "
            "'fabricated_or_unverifiable', "
            "'safety_risk', "
            "'user_requested_removal'"
            ")",
            name="ck_issue_request_attachment_events_reason_code",
        ),
        CheckConstraint(
            "from_status IS NULL OR from_status IN ("
            "'pending_review', "
            "'approved', "
            "'rejected', "
            "'hidden', "
            "'removal_requested', "
            "'removed', "
            "'cancelled'"
            ")",
            name="ck_issue_request_attachment_events_from_status",
        ),
        CheckConstraint(
            "to_status IN ("
            "'pending_review', "
            "'approved', "
            "'rejected', "
            "'hidden', "
            "'removal_requested', "
            "'removed', "
            "'cancelled'"
            ")",
            name="ck_issue_request_attachment_events_to_status",
        ),
        CheckConstraint(
            "from_visibility IS NULL OR from_visibility IN ('private', 'public', 'hidden')",
            name="ck_issue_request_attachment_events_from_visibility",
        ),
        CheckConstraint(
            "to_visibility IN ('private', 'public', 'hidden')",
            name="ck_issue_request_attachment_events_to_visibility",
        ),
        Index(
            "ix_issue_request_attachment_events_evidence_created",
            "evidence_id",
            "created_at",
        ),
        Index(
            "ix_issue_request_attachment_events_request_created",
            "request_id",
            "created_at",
        ),
        Index(
            "ix_issue_request_attachment_events_type_created",
            "event_type",
            "created_at",
        ),
    )

    event_id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    event_type: Mapped[IssueRequestAttachmentEventType] = mapped_column(
        String(80), nullable=False, index=True
    )
    request_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    room_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    evidence_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    actor_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    actor_role: Mapped[str | None] = mapped_column(String(80), nullable=True)
    from_status: Mapped[IssueRequestAttachmentStatus | None] = mapped_column(
        String(40), nullable=True
    )
    to_status: Mapped[IssueRequestAttachmentStatus] = mapped_column(
        String(40), nullable=False
    )
    from_visibility: Mapped[IssueRequestAttachmentVisibility | None] = mapped_column(
        String(40), nullable=True
    )
    to_visibility: Mapped[IssueRequestAttachmentVisibility] = mapped_column(
        String(40), nullable=False
    )
    reason_code: Mapped[IssueRequestEvidenceReasonCode | None] = mapped_column(
        String(80), nullable=True
    )
    internal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    public_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
