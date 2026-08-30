from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from crox.auth.clerk import ClerkIdentity
from crox.core.config import Settings
from crox.users.models import PlatformRole, User
from crox.users.repository import UserRepository
from crox.users.schemas import OnboardingUpdateRequest, PublicUserProfileResponse


class UserService:
    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self._repository = UserRepository(db)
        self._settings = settings or Settings()

    def resolve_clerk_user(self, identity: ClerkIdentity) -> User:
        identity = self._normalize_identity(identity)
        user = self._repository.get_by_clerk_user_id(identity.clerk_user_id)
        if user:
            return self._sync_clerk_profile(user, identity)

        user = self._find_existing_email_user(identity.email)
        if user:
            return self._link_clerk_identity(user, identity)

        return self._create_or_link_clerk_user(
            identity=identity,
            platform_role=self._initial_platform_role(identity),
        )

    def _create_or_link_clerk_user(
        self,
        *,
        identity: ClerkIdentity,
        platform_role: PlatformRole,
    ) -> User:
        try:
            return self._repository.create_clerk_user(
                clerk_user_id=identity.clerk_user_id,
                email=identity.email,
                display_name=identity.display_name,
                avatar_url=identity.avatar_url,
                platform_role=platform_role,
            )
        except IntegrityError:
            self._repository.rollback()

        user = self._repository.get_by_clerk_user_id(identity.clerk_user_id)
        if user:
            return user

        user = self._find_existing_email_user(identity.email)
        if user:
            return self._link_clerk_identity(user, identity)

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User account could not be linked. Please retry.",
        )

    def _initial_platform_role(self, identity: ClerkIdentity) -> PlatformRole:
        if (
            identity.email
            and identity.email.lower()
            in {
                bootstrap_email.strip().lower()
                for bootstrap_email in self._settings.bootstrap_admin_emails
            }
        ):
            return PlatformRole.ADMIN
        return PlatformRole.NORMAL_USER

    @staticmethod
    def _normalize_identity(identity: ClerkIdentity) -> ClerkIdentity:
        normalized_email = identity.email.strip().lower() if identity.email else None
        if normalized_email == "":
            normalized_email = None
        normalized_display_name = (
            identity.display_name.strip() if identity.display_name else None
        )
        if normalized_display_name == "":
            normalized_display_name = None
        normalized_avatar_url = identity.avatar_url.strip() if identity.avatar_url else None
        if normalized_avatar_url == "":
            normalized_avatar_url = None
        return ClerkIdentity(
            clerk_user_id=identity.clerk_user_id.strip(),
            email=normalized_email,
            display_name=normalized_display_name,
            avatar_url=normalized_avatar_url,
        )

    def _find_existing_email_user(self, email: str | None) -> User | None:
        if not email:
            return None
        return self._repository.get_by_email(email)

    def _link_clerk_identity(self, user: User, identity: ClerkIdentity) -> User:
        user.clerk_user_id = identity.clerk_user_id
        user.email = identity.email
        user.display_name = identity.display_name or user.display_name
        user.avatar_url = identity.avatar_url or user.avatar_url
        initial_role = self._initial_platform_role(identity)
        if (
            PlatformRole(user.platform_role) == PlatformRole.NORMAL_USER
            and initial_role != PlatformRole.NORMAL_USER
        ):
            user.platform_role = initial_role
        return self._repository.save(user)

    def _sync_clerk_profile(self, user: User, identity: ClerkIdentity) -> User:
        changed = False
        if identity.email and user.email != identity.email:
            user.email = identity.email
            changed = True
        if identity.display_name and user.display_name != identity.display_name:
            user.display_name = identity.display_name
            changed = True
        if identity.avatar_url and user.avatar_url != identity.avatar_url:
            user.avatar_url = identity.avatar_url
            changed = True
        if not changed:
            return user
        try:
            return self._repository.save(user)
        except IntegrityError:
            self._repository.rollback()
            return self._create_or_link_clerk_user(
                identity=identity,
                platform_role=self._initial_platform_role(identity),
            )

    def complete_onboarding(
        self, user: User, payload: OnboardingUpdateRequest
    ) -> User:
        username = payload.username.strip().lower()
        existing_user = self._repository.get_by_username(username)
        if existing_user and existing_user.id != user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username is already taken.",
            )

        user.username = username
        user.state = payload.state
        user.district = payload.district
        user.age_group = payload.age_group
        user.preferred_languages = payload.preferred_languages
        user.interest_topics = payload.interest_topics
        user.participation_intent = payload.participation_intent
        user.help_note = payload.help_note
        user.onboarding_completed_at = datetime.now(UTC)
        try:
            return self._repository.save(user)
        except IntegrityError as error:
            self._repository.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username is already taken.",
            ) from error

    def get_public_profile(self, handle: str) -> PublicUserProfileResponse:
        user = self._repository.get_by_public_handle(handle)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found.",
            )

        public_handle = user.username or f"user-{user.id[:8]}"
        return PublicUserProfileResponse(
            id=user.id,
            handle=public_handle,
            display_name=user.display_name or public_handle,
            avatar_url=user.avatar_url,
            username=user.username,
            state=user.state,
            district=user.district,
            preferred_languages=user.preferred_languages,
            interest_topics=user.interest_topics,
            participation_intent=user.participation_intent,
            help_note=user.help_note,
            platform_role=user.platform_role,
            issue_count=self._repository.count_public_issues_created_by(user),
            comment_count=self._repository.count_visible_comments_by(user),
            created_at=user.created_at,
            onboarding_completed_at=user.onboarding_completed_at,
        )

    def upsert_clerk_webhook_user(
        self,
        *,
        clerk_user_id: str,
        email: str | None,
        display_name: str | None,
        avatar_url: str | None = None,
    ) -> User:
        identity = ClerkIdentity(
            clerk_user_id=clerk_user_id,
            email=email,
            display_name=display_name,
            avatar_url=avatar_url,
        )
        identity = self._normalize_identity(identity)
        user = self._repository.get_by_clerk_user_id(identity.clerk_user_id)
        if not user:
            user = self._find_existing_email_user(email)
            if user:
                return self._link_clerk_identity(user, identity)

            return self._create_or_link_clerk_user(
                identity=identity,
                platform_role=self._initial_platform_role(identity),
            )

        user.email = identity.email
        user.display_name = identity.display_name
        user.avatar_url = identity.avatar_url
        return self._repository.save(user)

    def delete_clerk_webhook_user(self, *, clerk_user_id: str) -> bool:
        user = self._repository.get_by_clerk_user_id(clerk_user_id)
        if not user:
            return False
        user.email = None
        user.username = None
        user.display_name = "Deleted Crox user"
        user.avatar_url = None
        user.onboarding_completed_at = None
        self._repository.save(user)
        return True
