from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from crox.users.models import AccountStatus, PlatformRole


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
