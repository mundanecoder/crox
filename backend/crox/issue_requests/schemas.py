from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from crox.issue_requests.models import (
    IssueRequestAttachmentStatus,
    DuplicateCheckStatus,
    IssueRequestAttachmentType,
    IssueRequestStatus,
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
    scope: str = Field(min_length=2, max_length=40)
    state: str | None = Field(default=None, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    location: str = Field(min_length=2, max_length=160)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    evidence_note: str = Field(default="", max_length=1200)
    show_creator_name: bool = False
    requested_help_types: list[str] = Field(default_factory=list, max_length=8)

    @field_validator("requested_help_types")
    @classmethod
    def validate_requested_help_types(cls, values: list[str]) -> list[str]:
        return normalize_help_types(values)


class IssueRequestUpdate(IssueRequestCreate):
    pass


class IssueRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    creator_user_id: str
    title: str
    description: str
    topic: str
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
        if self.status == IssueRequestAttachmentStatus.SUBMITTED:
            raise ValueError("Attachment review status must be approved or rejected.")
        if self.status == IssueRequestAttachmentStatus.REJECTED and not self.review_reason.strip():
            raise ValueError("A rejection reason is required.")
        return self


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
    file_name: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=160)
    size_bytes: int = Field(gt=0, le=100 * 1024 * 1024)
    storage_key: str = Field(min_length=1, max_length=512)


class IssueRequestAttachmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    issue_request_id: str
    uploader_user_id: str
    attachment_type: IssueRequestAttachmentType
    file_name: str
    content_type: str
    size_bytes: int
    storage_key: str
    status: IssueRequestAttachmentStatus
    reviewed_by_user_id: str | None
    review_reason: str | None
    reviewed_at: datetime | None
    created_at: datetime


class IssueRequestAttachmentDownloadResponse(BaseModel):
    download_url: str
    expires_in_seconds: int
