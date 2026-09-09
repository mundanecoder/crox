from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from crox.capabilities.models import CapabilityScopeType, UserCapability


class UserCapabilityGrantUpdate(BaseModel):
    enabled: bool
    reason: str = Field(min_length=5, max_length=1200)
    expires_at: datetime | None = None
    scope_type: CapabilityScopeType = CapabilityScopeType.GLOBAL
    state: str | None = Field(default=None, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    issue_id: str | None = None

    @model_validator(mode="after")
    def require_reason(self) -> "UserCapabilityGrantUpdate":
        self.reason = self.reason.strip()
        self.state = self.state.strip() if self.state else None
        self.district = self.district.strip() if self.district else None
        self.issue_id = self.issue_id.strip() if self.issue_id else None
        if not self.reason:
            raise ValueError("Reason is required.")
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


class UserCapabilityGrantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    capability: UserCapability
    scope_type: CapabilityScopeType
    state: str | None
    district: str | None
    issue_id: str | None
    granted_by_admin_id: str
    reason: str
    expires_at: datetime | None
    revoked_at: datetime | None
    revoked_by_admin_id: str | None
    revoke_reason: str | None
    created_at: datetime
    updated_at: datetime
