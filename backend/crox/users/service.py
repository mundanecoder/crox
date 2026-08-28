from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from crox.auth.clerk import ClerkIdentity
from crox.core.config import Settings
from crox.users.models import PlatformRole, User
from crox.users.repository import UserRepository
from crox.users.schemas import OnboardingUpdateRequest


class UserService:
    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self._repository = UserRepository(db)
        self._settings = settings or Settings()

    def resolve_clerk_user(self, identity: ClerkIdentity) -> User:
        user = self._repository.get_by_clerk_user_id(identity.clerk_user_id)
        if user:
            return user

        return self._repository.create_clerk_user(
            clerk_user_id=identity.clerk_user_id,
            email=identity.email,
            display_name=identity.display_name,
            platform_role=self._initial_platform_role(identity),
        )

    def _initial_platform_role(self, identity: ClerkIdentity) -> PlatformRole:
        if (
            identity.email
            and identity.email.lower() in self._settings.bootstrap_admin_emails
        ):
            return PlatformRole.ADMIN
        return PlatformRole.NORMAL_USER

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

    def upsert_clerk_webhook_user(
        self,
        *,
        clerk_user_id: str,
        email: str | None,
        display_name: str | None,
    ) -> User:
        user = self._repository.get_by_clerk_user_id(clerk_user_id)
        if not user:
            return self._repository.create_clerk_user(
                clerk_user_id=clerk_user_id,
                email=email,
                display_name=display_name,
                platform_role=self._initial_platform_role(
                    ClerkIdentity(
                        clerk_user_id=clerk_user_id,
                        email=email,
                        display_name=display_name,
                    )
                ),
            )

        user.email = email
        user.display_name = display_name
        return self._repository.save(user)

    def delete_clerk_webhook_user(self, *, clerk_user_id: str) -> bool:
        user = self._repository.get_by_clerk_user_id(clerk_user_id)
        if not user:
            return False
        self._repository.delete(user)
        return True
