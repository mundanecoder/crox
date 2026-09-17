from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from crox.capabilities.models import CapabilityScopeType
from crox.moderators.models import ModeratorAction
from crox.moderators.schemas import ModeratorAssignmentResponse
from crox.users.models import AccountStatus, PlatformRole


class AdminUserCapabilityGrantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    capability: str
    scope_type: CapabilityScopeType
    state: str | None
    district: str | None
    issue_id: str | None
    reason: str
    expires_at: datetime | None
    created_at: datetime


class AdminUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str | None
    display_name: str | None
    username: str | None
    platform_role: PlatformRole
    account_status: AccountStatus
    suspended_until: datetime | None
    restriction_reason: str | None
    restriction_note: str | None
    restricted_by_user_id: str | None
    restricted_at: datetime | None
    onboarding_completed_at: datetime | None
    active_capabilities: list[str] = Field(default_factory=list)
    active_capability_grants: list[AdminUserCapabilityGrantResponse] = Field(default_factory=list)
    moderator_assignments: list[ModeratorAssignmentResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class AdminUserPageResponse(BaseModel):
    items: list[AdminUserResponse]
    total: int
    limit: int
    offset: int


class UserRestrictionHistoryItemResponse(BaseModel):
    id: str
    event_type: str
    actor_user_id: str
    actor_display_name: str | None
    actor_email: str | None
    target_user_id: str | None
    old_account_status: str | None
    new_account_status: str | None
    old_suspended_until: str | None
    suspended_until: str | None
    reason: str | None
    internal_note: str | None
    created_at: datetime


class RoleCatalogResponse(BaseModel):
    role: PlatformRole
    permissions: list[str]


class RolePermissionsUpdateRequest(BaseModel):
    permissions: list[str]


class AdminPlatformRoleUpdateRequest(BaseModel):
    platform_role: PlatformRole
    state: str | None = Field(default=None, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    topics: list[str] = Field(default_factory=list, max_length=20)
    allowed_actions: list[ModeratorAction] = Field(default_factory=list, max_length=8)
    reason: str | None = Field(default=None, max_length=1200)
    expires_at: datetime | None = None

    @field_validator("state", "district", "reason")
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


class UserRestrictionUpdateRequest(BaseModel):
    account_status: AccountStatus
    reason: str = Field(min_length=5, max_length=1200)
    suspended_until: datetime | None = None
    internal_note: str | None = Field(default=None, max_length=1200)

    @field_validator("reason")
    @classmethod
    def strip_reason(cls, value: str) -> str:
        return value.strip()

    @field_validator("internal_note")
    @classmethod
    def strip_optional_internal_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip()
        return text or None

    @model_validator(mode="after")
    def validate_status_fields(self) -> "UserRestrictionUpdateRequest":
        if (
            self.account_status == AccountStatus.SUSPENDED
            and self.suspended_until is None
        ):
            raise ValueError("Suspension requires an end time.")
        if self.account_status != AccountStatus.SUSPENDED:
            self.suspended_until = None
        return self


class UserClipUploadAccessUpdateRequest(BaseModel):
    enabled: bool
    reason: str = Field(min_length=5, max_length=1200)
    expires_at: datetime | None = None
    scope_type: CapabilityScopeType = CapabilityScopeType.GLOBAL
    state: str | None = Field(default=None, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    issue_id: str | None = None

    @field_validator("reason")
    @classmethod
    def strip_reason(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def validate_scope(self) -> "UserClipUploadAccessUpdateRequest":
        self.state = self.state.strip() if self.state else None
        self.district = self.district.strip() if self.district else None
        self.issue_id = self.issue_id.strip() if self.issue_id else None
        if self.scope_type in {
            CapabilityScopeType.STATE,
            CapabilityScopeType.DISTRICT,
        } and not self.state:
            raise ValueError("State is required for scoped clip access.")
        if self.scope_type == CapabilityScopeType.DISTRICT and not self.district:
            raise ValueError("District is required for district clip access.")
        if self.scope_type == CapabilityScopeType.ISSUE and not self.issue_id:
            raise ValueError("Issue room is required for issue clip access.")
        return self
