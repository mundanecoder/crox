from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from crox.capabilities.schemas import UserCapabilityGrantResponse
from crox.moderators.schemas import ModeratorAssignmentResponse
from crox.users.models import AccountStatus, PlatformRole, ProfileVisibility


ONBOARDING_PARTICIPATION_INTENTS = {
    "follow",
    "share",
    "evidence",
    "verify",
    "discuss",
    "expertise",
    "journalism",
    "community_support",
}


class CurrentUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    clerk_user_id: str
    email: str | None
    display_name: str | None
    avatar_url: str | None
    username: str | None
    username_updated_at: datetime | None
    state: str | None
    district: str | None
    age_group: str | None
    preferred_languages: list[str]
    interest_topics: list[str]
    participation_intent: str | None
    participation_intents: list[str]
    profession: str | None
    help_note: str | None
    profile_visibility: ProfileVisibility
    show_display_name_on_profile: bool
    show_email_on_profile: bool
    show_location_on_profile: bool
    show_languages_on_profile: bool
    show_topics_on_profile: bool
    show_participation_intent_on_profile: bool
    show_help_note_on_profile: bool
    onboarding_completed_at: datetime | None
    article_19_comment_acknowledged_at: datetime | None
    platform_role: PlatformRole
    account_status: AccountStatus
    suspended_until: datetime | None
    restriction_reason: str | None
    restricted_at: datetime | None
    video_upload_paused_until: datetime | None
    video_upload_blocked_at: datetime | None
    video_upload_restriction_reason: str | None
    permissions: list[str] = Field(default_factory=list)
    active_capabilities: list[str] = Field(default_factory=list)
    active_capability_grants: list[UserCapabilityGrantResponse] = Field(
        default_factory=list
    )
    moderator_assignments: list[ModeratorAssignmentResponse] = Field(default_factory=list)
    follower_count: int = 0
    following_count: int = 0
    created_at: datetime
    updated_at: datetime


class PublicUserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    handle: str
    display_name: str
    avatar_url: str | None
    username: str | None
    email: str | None = None
    state: str | None
    district: str | None
    preferred_languages: list[str]
    interest_topics: list[str]
    participation_intent: str | None
    help_note: str | None
    profile_visibility: ProfileVisibility
    platform_role: PlatformRole
    issue_count: int
    comment_count: int
    follower_count: int
    following_count: int
    created_at: datetime
    onboarding_completed_at: datetime | None


class ProfileRelationshipResponse(BaseModel):
    handle: str
    is_following: bool
    follower_count: int
    following_count: int


class ProfileContactRequestCreate(BaseModel):
    message: str | None = Field(default=None, max_length=500)

    @field_validator("message")
    @classmethod
    def strip_optional_message(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip()
        return text or None


class ProfileContactRequestResponse(BaseModel):
    id: str
    requester_user_id: str
    recipient_user_id: str
    requester_handle: str
    requester_display_name: str
    requester_avatar_url: str | None
    status: str
    message: str | None
    created_at: datetime
    updated_at: datetime


class ProfileContactRequestPageResponse(BaseModel):
    items: list[ProfileContactRequestResponse]
    total: int
    limit: int
    offset: int


class PlatformRoleUpdateRequest(BaseModel):
    platform_role: PlatformRole


class UserSettingsUpdateRequest(BaseModel):
    username: str | None = Field(default=None, min_length=2, max_length=40)
    profile_visibility: ProfileVisibility = ProfileVisibility.PUBLIC
    show_display_name_on_profile: bool = True
    show_email_on_profile: bool
    show_location_on_profile: bool
    show_languages_on_profile: bool
    show_topics_on_profile: bool
    show_participation_intent_on_profile: bool
    show_help_note_on_profile: bool

    @field_validator("username")
    @classmethod
    def strip_optional_username(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip().lower()
        if not text:
            raise ValueError("Username cannot be blank.")
        return text


class OnboardingUpdateRequest(BaseModel):
    username: str = Field(min_length=2, max_length=40)
    state: str = Field(min_length=2, max_length=80)
    district: str = Field(min_length=2, max_length=80)
    age_group: str = Field(min_length=2, max_length=40)
    preferred_languages: list[str] = Field(min_length=1, max_length=8)
    interest_topics: list[str] = Field(min_length=1, max_length=5)
    participation_intent: str = Field(min_length=2, max_length=40)
    participation_intents: list[str] = Field(default_factory=list, max_length=4)
    profession: str | None = Field(default=None, max_length=120)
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

    @field_validator("participation_intents")
    @classmethod
    def strip_and_validate_participation_intents(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for value in values:
            intent = value.strip()
            if not intent:
                continue
            if intent not in ONBOARDING_PARTICIPATION_INTENTS:
                raise ValueError("Choose a valid Croxz use.")
            if intent not in cleaned:
                cleaned.append(intent)
        return cleaned

    @field_validator("profession")
    @classmethod
    def strip_optional_profession(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip()
        return text or None
