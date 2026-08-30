from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from crox.users.models import PlatformRole


class CurrentUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    clerk_user_id: str
    email: str | None
    display_name: str | None
    avatar_url: str | None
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


class PublicUserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    handle: str
    display_name: str
    avatar_url: str | None
    username: str | None
    state: str | None
    district: str | None
    preferred_languages: list[str]
    interest_topics: list[str]
    participation_intent: str | None
    help_note: str | None
    platform_role: PlatformRole
    issue_count: int
    comment_count: int
    created_at: datetime
    onboarding_completed_at: datetime | None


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
    help_note: str = Field(min_length=10, max_length=420)

    @field_validator(
        "username",
        "state",
        "district",
        "age_group",
        "participation_intent",
        "help_note",
    )
    @classmethod
    def strip_and_require_text(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("Field cannot be blank.")
        return text

    @field_validator("preferred_languages", "interest_topics")
    @classmethod
    def strip_and_require_list_items(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values if value.strip()]
        if not cleaned:
            raise ValueError("Choose at least one option.")
        return cleaned
