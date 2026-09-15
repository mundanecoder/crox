from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from crox.moderators.models import (
    ModeratorAction,
    ModeratorAssignmentStatus,
    ModeratorInvitationStatus,
)


class ModeratorInvitationCreate(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    state: str = Field(min_length=2, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    topics: list[str] = Field(default_factory=list, max_length=20)
    allowed_actions: list[ModeratorAction] = Field(
        default_factory=lambda: [
            ModeratorAction.CREATE_ISSUE_REQUESTS,
            ModeratorAction.REVIEW_ISSUE_REQUESTS,
        ],
        min_length=1,
        max_length=8,
    )
    invitation_reason: str = Field(min_length=5, max_length=1200)
    admin_note: str | None = Field(default=None, max_length=1200)
    expires_at: datetime | None = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        text = value.strip().lower()
        if "@" not in text or text.startswith("@") or text.endswith("@"):
            raise ValueError("A valid invite email is required.")
        return text

    @field_validator("state", "invitation_reason")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("This field is required.")
        return text

    @field_validator("district", "admin_note")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip()
        return text or None

    @field_validator("topics")
    @classmethod
    def normalize_topics(cls, values: list[str]) -> list[str]:
        normalized: list[str] = []
        for value in values:
            text = value.strip().lower().replace("-", "_").replace(" ", "_")
            if text and text not in normalized:
                normalized.append(text)
        return normalized


class ModeratorInvitationAccept(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    location: str = Field(min_length=2, max_length=160)
    reason: str = Field(min_length=20, max_length=3000)
    experience: str = Field(min_length=10, max_length=3000)
    affiliation: str | None = Field(default=None, max_length=1200)
    conflict_of_interest: str = Field(min_length=5, max_length=3000)
    agrees_evidence_rules: bool
    agrees_conflict_rules: bool
    agrees_audit_log: bool
    agrees_removal: bool

    @field_validator(
        "full_name",
        "location",
        "reason",
        "experience",
        "conflict_of_interest",
    )
    @classmethod
    def strip_required_acceptance_text(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("This field is required.")
        return text

    @field_validator("affiliation")
    @classmethod
    def strip_optional_acceptance_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip()
        return text or None

    @model_validator(mode="after")
    def require_all_agreements(self) -> "ModeratorInvitationAccept":
        if not (
            self.agrees_evidence_rules
            and self.agrees_conflict_rules
            and self.agrees_audit_log
            and self.agrees_removal
        ):
            raise ValueError("All moderator responsibility acknowledgements are required.")
        return self


class ModeratorInvitationReview(BaseModel):
    status: ModeratorInvitationStatus
    review_reason: str = Field(min_length=5, max_length=1200)

    @model_validator(mode="after")
    def require_reviewable_status(self) -> "ModeratorInvitationReview":
        if self.status not in {
            ModeratorInvitationStatus.APPROVED,
            ModeratorInvitationStatus.REJECTED,
            ModeratorInvitationStatus.CANCELLED,
        }:
            raise ValueError("Invitation review must approve, reject, or cancel.")
        return self


class ModeratorInvitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    token: str
    email: str
    invited_user_id: str | None
    invited_by_admin_id: str
    state: str
    district: str | None
    topics: list[str]
    allowed_actions: list[ModeratorAction]
    invitation_reason: str
    admin_note: str | None
    status: ModeratorInvitationStatus
    expires_at: datetime | None
    accepted_by_user_id: str | None
    accepted_at: datetime | None
    acceptance_full_name: str | None
    acceptance_location: str | None
    acceptance_reason: str | None
    acceptance_experience: str | None
    acceptance_affiliation: str | None
    conflict_of_interest: str | None
    reviewed_by_admin_id: str | None
    reviewed_at: datetime | None
    review_reason: str | None
    created_at: datetime
    updated_at: datetime


class ModeratorAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    assigned_by_admin_id: str
    source_invitation_id: str | None
    state: str
    district: str | None
    topics: list[str]
    allowed_actions: list[str]
    status: str
    starts_at: datetime
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime
