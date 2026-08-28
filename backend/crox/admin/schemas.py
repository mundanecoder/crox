from datetime import datetime

from pydantic import BaseModel, ConfigDict

from crox.users.models import PlatformRole


class AdminUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str | None
    display_name: str | None
    username: str | None
    platform_role: PlatformRole
    onboarding_completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AdminUserPageResponse(BaseModel):
    items: list[AdminUserResponse]
    total: int
    limit: int
    offset: int


class RoleCatalogResponse(BaseModel):
    role: PlatformRole
    permissions: list[str]


class RolePermissionsUpdateRequest(BaseModel):
    permissions: list[str]
