from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from crox.users.models import PlatformRole


class CurrentUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    clerk_user_id: str
    email: str | None
    display_name: str | None
    username: str | None
    state: str | None
    district: str | None
    age_group: str | None
    preferred_languages: list[str]
    interest_topics: list[str]
    participation_intent: str | None
    help_note: str | None
    onboarding_completed_at: datetime | None
    platform_role: PlatformRole
    permissions: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class PlatformRoleUpdateRequest(BaseModel):
    platform_role: PlatformRole


class OnboardingUpdateRequest(BaseModel):
    username: str = Field(min_length=2, max_length=40)
    state: str = Field(min_length=2, max_length=80)
    district: str = Field(min_length=2, max_length=80)
    age_group: str = Field(min_length=2, max_length=40)
    preferred_languages: list[str] = Field(min_length=1, max_length=8)
    interest_topics: list[str] = Field(min_length=1, max_length=5)
    participation_intent: str = Field(min_length=2, max_length=40)
    help_note: str = Field(default="", max_length=420)
