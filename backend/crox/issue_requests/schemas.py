from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from crox.issue_requests.evidence_policy import EvidenceAction
from crox.issue_requests.models import (
    IssueRequestAttachmentVisibility,
    IssueRequestEvidenceReasonCode,
    IssueRequestEvidenceType,
    IssueRequestAttachmentStatus,
    IssueRequestStorageCleanupStatus,
    DuplicateCheckStatus,
    IssueClipPolicy,
    IssueCommentPolicy,
    IssueCreatorIdentityPolicy,
    IssueEvidencePolicy,
    IssueOwnershipMode,
    IssueRequestAttachmentType,
    IssueRequestType,
    IssueUrgencyLevel,
    IssueRequestStatus,
    RoomIntent,
    RoomType,
)
from crox.users.models import PlatformRole


HELP_TYPE_LABELS = {
    "local_verification": "Local verification",
    "legal_help": "Legal help",
    "media_coverage": "Media coverage",
    "subject_expert": "Subject expert",
    "ngo_support": "NGO / volunteer support",
    "government_escalation": "Government escalation",
    "emergency_attention": "Emergency attention",
}


def normalize_help_types(values: list[str]) -> list[str]:
    normalized: list[str] = []
    for value in values:
        normalized_value = value.strip().lower().replace("-", "_").replace(" ", "_")
        if not normalized_value:
            continue
        if normalized_value not in HELP_TYPE_LABELS:
            raise ValueError(f"Unsupported help type: {value}")
        if normalized_value not in normalized:
            normalized.append(normalized_value)
    return normalized


class IssueRequestCreate(BaseModel):
    title: str = Field(min_length=8, max_length=160)
    description: str = Field(min_length=20, max_length=3000)
    topic: str = Field(min_length=2, max_length=80)
    room_type: RoomType = RoomType.ISSUE
    room_intent: RoomIntent = RoomIntent.ACTION_NEEDED
    issue_type: IssueRequestType | None = None
    short_summary: str | None = Field(default=None, max_length=220)
    urgency_level: IssueUrgencyLevel | None = None
    why_now: str | None = Field(default=None, max_length=1200)
    public_interest_reason: str | None = Field(default=None, max_length=1200)
    ownership_mode: IssueOwnershipMode = IssueOwnershipMode.PUBLIC_ISSUE
    comments_policy: IssueCommentPolicy | None = None
    evidence_policy: IssueEvidencePolicy | None = None
    clips_policy: IssueClipPolicy | None = None
    creator_identity_policy: IssueCreatorIdentityPolicy | None = None
    affected_groups: list[str] = Field(default_factory=list, max_length=12)
    affected_scope: str | None = Field(default=None, max_length=1200)
    impact_started_at: str | None = Field(default=None, max_length=120)
    is_recurring: bool = False
    responsible_parties: list[str] = Field(default_factory=list, max_length=12)
    prior_complaint_reference: str | None = Field(default=None, max_length=220)
    official_document_note: str | None = Field(default=None, max_length=1200)
    desired_outcomes: list[str] = Field(default_factory=list, max_length=12)
    first_public_action: str | None = Field(default=None, max_length=1200)
    supporting_links: list[str] = Field(default_factory=list, max_length=10)
    scope: str = Field(min_length=2, max_length=40)
    state: str | None = Field(default=None, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    location: str | None = Field(default=None, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    evidence_note: str = Field(default="", max_length=1200)
    show_creator_name: bool = False
    requested_help_types: list[str] = Field(default_factory=list, max_length=8)

    @field_validator("requested_help_types")
    @classmethod
    def validate_requested_help_types(cls, values: list[str]) -> list[str]:
        return normalize_help_types(values)

    @field_validator(
        "affected_groups",
        "responsible_parties",
        "desired_outcomes",
        "supporting_links",
    )
    @classmethod
    def validate_case_lists(cls, values: list[str]) -> list[str]:
        normalized: list[str] = []
        for value in values:
            item = value.strip()
            if not item:
                continue
            if len(item) > 500:
                raise ValueError("Case file list items must be 500 characters or fewer.")
            if item not in normalized:
                normalized.append(item)
        return normalized

    @field_validator("short_summary")
    @classmethod
    def validate_short_summary(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if len(value) < 30:
            raise ValueError("Short public summary must be at least 30 characters.")
        return value

    @field_validator("why_now", "public_interest_reason")
    @classmethod
    def validate_brief_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if len(value) < 30:
            raise ValueError("Issue brief reasons must be at least 30 characters.")
        return value

    @field_validator(
        "title",
        "description",
        "topic",
        "short_summary",
        "why_now",
        "public_interest_reason",
        "affected_scope",
        "impact_started_at",
        "prior_complaint_reference",
        "official_document_note",
        "first_public_action",
        "scope",
        "state",
        "district",
        "location",
        "evidence_note",
        mode="before",
    )
    @classmethod
    def strip_text_fields(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("district", mode="after")
    @classmethod
    def normalize_optional_district(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value or None

    @model_validator(mode="after")
    def validate_scope_geography(self) -> "IssueRequestCreate":
        scope_key = _scope_key(self.scope)
        location = self.location.strip() if self.location else ""
        location_district, location_state = _location_parts(location)

        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be provided together.")

        if scope_key == "locality":
            if not self.state and location_state:
                self.state = location_state
            if not self.state:
                raise ValueError("Locality requests require a state.")
            if not location:
                raise ValueError("Locality requests require a primary place name.")
            self.location = location
            return self

        if scope_key == "district":
            if not self.state and location_state:
                self.state = location_state
            if not self.district and location_district:
                self.district = location_district
            if not self.state:
                raise ValueError("District requests require a state.")
            if not self.district:
                raise ValueError("District requests require a district.")
            self.location = location or f"{self.district}, {self.state}"
            return self

        if scope_key == "state":
            if not self.state and location:
                self.state = location
            if not self.state:
                raise ValueError("State-wide requests require a state.")
            self.location = location or self.state
            return self

        if scope_key == "india_wide":
            self.location = location or "India-wide"
            return self

        if not location:
            raise ValueError("Room requests require a primary place name.")
        self.location = location
        return self


class IssueRequestUpdate(IssueRequestCreate):
    pass


def _scope_key(value: str) -> str:
    return value.strip().lower().replace("-", "_").replace(" ", "_")


def _location_parts(value: str) -> tuple[str | None, str | None]:
    parts = [part.strip() for part in value.split(",") if part.strip()]
    if len(parts) < 2:
        return (None, None)
    return (parts[0], parts[-1])


class IssueRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    creator_user_id: str
    title: str
    description: str
    topic: str
    room_type: RoomType
    room_intent: RoomIntent
    issue_type: IssueRequestType | None
    short_summary: str | None
    urgency_level: IssueUrgencyLevel | None
    why_now: str | None
    public_interest_reason: str | None
    ownership_mode: IssueOwnershipMode
    comments_policy: IssueCommentPolicy
    evidence_policy: IssueEvidencePolicy
    clips_policy: IssueClipPolicy
    creator_identity_policy: IssueCreatorIdentityPolicy
    affected_groups: list[str] | None = None
    affected_scope: str | None
    impact_started_at: str | None
    is_recurring: bool | None = False
    responsible_parties: list[str] | None = None
    prior_complaint_reference: str | None
    official_document_note: str | None
    desired_outcomes: list[str] | None = None
    first_public_action: str | None
    supporting_links: list[str] | None = None
    scope: str
    state: str | None
    district: str | None
    location: str
    latitude: float | None
    longitude: float | None
    evidence_note: str
    show_creator_name: bool
    requested_help_types: list[str] = Field(default_factory=list)
    approved_help_types: list[str] = Field(default_factory=list)
    duplicate_check_status: DuplicateCheckStatus
    possible_duplicate_issue_request_id: str | None
    duplicate_of_issue_id: str | None
    duplicate_redirected_at: datetime | None
    status: IssueRequestStatus
    reviewed_by_user_id: str | None
    assigned_reviewer_user_id: str | None
    review_reason: str | None
    reviewed_at: datetime | None
    pending_title: str | None
    pending_description: str | None
    pending_topic: str | None
    pending_room_type: RoomType | None
    pending_room_intent: RoomIntent | None
    pending_issue_type: IssueRequestType | None
    pending_short_summary: str | None
    pending_urgency_level: IssueUrgencyLevel | None
    pending_why_now: str | None
    pending_public_interest_reason: str | None
    pending_ownership_mode: IssueOwnershipMode | None
    pending_comments_policy: IssueCommentPolicy | None
    pending_evidence_policy: IssueEvidencePolicy | None
    pending_clips_policy: IssueClipPolicy | None
    pending_creator_identity_policy: IssueCreatorIdentityPolicy | None
    pending_affected_groups: list[str] | None = None
    pending_affected_scope: str | None
    pending_impact_started_at: str | None
    pending_is_recurring: bool | None
    pending_responsible_parties: list[str] | None = None
    pending_prior_complaint_reference: str | None
    pending_official_document_note: str | None
    pending_desired_outcomes: list[str] | None = None
    pending_first_public_action: str | None
    pending_supporting_links: list[str] | None = None
    pending_scope: str | None
    pending_state: str | None
    pending_district: str | None
    pending_location: str | None
    pending_latitude: float | None
    pending_longitude: float | None
    pending_evidence_note: str | None
    pending_show_creator_name: bool | None
    pending_requested_help_types: list[str] | None = None
    pending_duplicate_check_status: DuplicateCheckStatus | None
    pending_possible_duplicate_issue_request_id: str | None
    pending_update_created_at: datetime | None
    created_at: datetime
    updated_at: datetime


class IssueRequestPageResponse(BaseModel):
    items: list[IssueRequestResponse]
    total: int
    limit: int
    offset: int


class IssueRequestReview(BaseModel):
    status: IssueRequestStatus
    review_reason: str = Field(default="", max_length=1200)
    approved_help_types: list[str] | None = Field(default=None, max_length=8)
    duplicate_of_issue_id: str | None = Field(default=None, max_length=80)

    @field_validator("approved_help_types")
    @classmethod
    def validate_approved_help_types(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            return None
        return normalize_help_types(values)

    @model_validator(mode="after")
    def require_final_review_fields(self) -> "IssueRequestReview":
        if self.status == IssueRequestStatus.REJECTED and not self.review_reason.strip():
            raise ValueError("A rejection reason is required.")
        if self.status == IssueRequestStatus.DUPLICATE_REDIRECTED:
            if not self.review_reason.strip():
                raise ValueError("A duplicate redirect reason is required.")
            if not self.duplicate_of_issue_id:
                raise ValueError("A duplicate issue room is required.")
        if self.status == IssueRequestStatus.SUBMITTED:
            raise ValueError("Review status must be approved, rejected, or duplicate redirected.")
        return self


class IssueRequestAttachmentReview(BaseModel):
    status: IssueRequestAttachmentStatus
    review_reason: str = Field(default="", max_length=1200)

    @model_validator(mode="after")
    def require_final_attachment_status(self) -> "IssueRequestAttachmentReview":
        if self.status not in {
            IssueRequestAttachmentStatus.APPROVED,
            IssueRequestAttachmentStatus.REJECTED,
        }:
            raise ValueError("Attachment review status must be approved or rejected.")
        if self.status == IssueRequestAttachmentStatus.REJECTED and not self.review_reason.strip():
            raise ValueError("A rejection reason is required.")
        return self


class IssueRequestAttachmentHide(BaseModel):
    reason_code: IssueRequestEvidenceReasonCode
    internal_reason: str = Field(min_length=5, max_length=1200)
    public_reason: str | None = Field(default=None, max_length=1200)

    @field_validator("internal_reason", "public_reason", mode="before")
    @classmethod
    def strip_hide_reasons(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("internal_reason")
    @classmethod
    def require_internal_reason_text(cls, value: str) -> str:
        if not value:
            raise ValueError("An internal reason is required.")
        return value

    @field_validator("public_reason")
    @classmethod
    def normalize_public_reason(cls, value: str | None) -> str | None:
        return value or None


class IssueRequestAttachmentRemovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason_code: IssueRequestEvidenceReasonCode
    public_reason: str = Field(min_length=5, max_length=1200)

    @field_validator("public_reason", mode="before")
    @classmethod
    def strip_public_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("public_reason")
    @classmethod
    def require_public_reason_text(cls, value: str) -> str:
        if not value:
            raise ValueError("A public removal reason is required.")
        return value


class IssueRequestAttachmentRemovalDenial(BaseModel):
    model_config = ConfigDict(extra="forbid")

    public_reason: str = Field(min_length=5, max_length=1200)

    @field_validator("public_reason", mode="before")
    @classmethod
    def strip_public_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("public_reason")
    @classmethod
    def require_public_reason_text(cls, value: str) -> str:
        if not value:
            raise ValueError("A public denial reason is required.")
        return value


class IssueRequestAttachmentRemovalApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason_code: IssueRequestEvidenceReasonCode
    public_reason: str = Field(min_length=5, max_length=1200)

    @field_validator("public_reason", mode="before")
    @classmethod
    def strip_public_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("public_reason")
    @classmethod
    def require_public_reason_text(cls, value: str) -> str:
        if not value:
            raise ValueError("A public approval reason is required.")
        return value


class IssueRequestAttachmentRestore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    internal_reason: str = Field(min_length=5, max_length=1200)
    public_reason: str | None = Field(default=None, max_length=1200)

    @field_validator("internal_reason", "public_reason", mode="before")
    @classmethod
    def strip_reasons(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("internal_reason")
    @classmethod
    def require_internal_reason_text(cls, value: str) -> str:
        if not value:
            raise ValueError("An internal restoration reason is required.")
        return value

    @field_validator("public_reason")
    @classmethod
    def normalize_public_reason(cls, value: str | None) -> str | None:
        return value or None


class IssueRequestAttachmentForceRemove(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason_code: IssueRequestEvidenceReasonCode
    internal_reason: str = Field(min_length=5, max_length=1200)
    public_reason: str | None = Field(default=None, max_length=1200)

    @field_validator("internal_reason", "public_reason", mode="before")
    @classmethod
    def strip_reasons(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("internal_reason")
    @classmethod
    def require_internal_reason_text(cls, value: str) -> str:
        if not value:
            raise ValueError("An internal force-removal reason is required.")
        return value

    @field_validator("public_reason")
    @classmethod
    def normalize_public_reason(cls, value: str | None) -> str | None:
        return value or None


class IssueRequestAssignment(BaseModel):
    assigned_reviewer_user_id: str | None = None


class IssueRequestReviewerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str | None
    display_name: str | None
    platform_role: PlatformRole


class IssueRequestAttachmentUploadCreate(BaseModel):
    file_name: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=160)
    size_bytes: int = Field(gt=0, le=100 * 1024 * 1024)
    attachment_type: IssueRequestAttachmentType = IssueRequestAttachmentType.OTHER


class IssueRequestAttachmentUploadResponse(BaseModel):
    upload_url: str
    method: str
    headers: dict[str, str]
    storage_key: str
    expires_in_seconds: int


class IssueRequestAttachmentCreate(BaseModel):
    attachment_type: IssueRequestAttachmentType = IssueRequestAttachmentType.OTHER
    evidence_type: IssueRequestEvidenceType = IssueRequestEvidenceType.OTHER
    file_name: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=160)
    size_bytes: int = Field(gt=0, le=100 * 1024 * 1024)
    storage_key: str = Field(min_length=1, max_length=512)


class IssueRequestAttachmentReplacementCreate(IssueRequestAttachmentCreate):
    pass


class IssueRequestAttachmentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_type: IssueRequestEvidenceType


class _IssueRequestAttachmentResponseBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    issue_request_id: str
    attachment_type: IssueRequestAttachmentType
    evidence_type: IssueRequestEvidenceType
    replaces_evidence_id: str | None
    file_name: str
    content_type: str
    size_bytes: int
    status: IssueRequestAttachmentStatus
    visibility: IssueRequestAttachmentVisibility
    review_reason: str | None
    public_reason: str | None
    reviewed_at: datetime | None
    created_at: datetime
    allowed_actions: list[EvidenceAction] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_valid_attachment_state(self) -> "_IssueRequestAttachmentResponseBase":
        from crox.issue_requests.models import is_valid_attachment_state

        if not is_valid_attachment_state(
            status=self.status,
            visibility=self.visibility,
        ):
            raise ValueError("Attachment status and visibility combination is invalid.")
        return self


class IssueRequestAttachmentRequesterResponse(_IssueRequestAttachmentResponseBase):
    pass


class IssueRequestAttachmentModeratorResponse(_IssueRequestAttachmentResponseBase):
    uploader_user_id: str
    reviewed_by_user_id: str | None
    removal_reason_code: IssueRequestEvidenceReasonCode | None
    removed_at: datetime | None
    removed_by_user_id: str | None
    internal_reason: str | None
    storage_cleanup_status: IssueRequestStorageCleanupStatus


class IssueRequestAttachmentDownloadResponse(BaseModel):
    download_url: str
    expires_in_seconds: int
