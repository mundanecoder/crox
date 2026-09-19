from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from crox.auth.clerk import ClerkIdentity
from crox.audit_logs.repository import AuditLogRepository
from crox.authz.context import ActorContext
from crox.core.config import Settings
from crox.notifications.service import NotificationService
from crox.users.models import AccountStatus, PlatformRole, ProfileVisibility, User
from crox.users.repository import UserRepository
from crox.users.schemas import (
    OnboardingUpdateRequest,
    ProfileContactRequestCreate,
    ProfileContactRequestPageResponse,
    ProfileContactRequestResponse,
    ProfileRelationshipResponse,
    PublicUserProfileResponse,
    UserSettingsUpdateRequest,
)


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
            return PlatformRole.SUPER_ADMIN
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
        user.username_updated_at = user.username_updated_at or datetime.now(UTC)
        user.state = payload.state
        user.district = payload.district
        user.age_group = payload.age_group
        user.preferred_languages = payload.preferred_languages
        user.interest_topics = payload.interest_topics
        user.participation_intent = payload.participation_intent
        user.participation_intents = payload.participation_intents
        user.profession = payload.profession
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

    def update_settings(self, user: User, payload: UserSettingsUpdateRequest) -> User:
        next_username = payload.username.strip().lower() if payload.username else None
        if next_username and next_username != user.username:
            self._ensure_username_can_change(user)
            existing_user = self._repository.get_by_username(next_username)
            if existing_user and existing_user.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Username is already taken.",
                )
            user.username = next_username
            user.username_updated_at = datetime.now(UTC)

        user.show_display_name_on_profile = payload.show_display_name_on_profile
        user.show_email_on_profile = payload.show_email_on_profile
        user.show_location_on_profile = payload.show_location_on_profile
        user.show_languages_on_profile = payload.show_languages_on_profile
        user.show_topics_on_profile = payload.show_topics_on_profile
        user.show_participation_intent_on_profile = (
            payload.show_participation_intent_on_profile
        )
        user.show_help_note_on_profile = payload.show_help_note_on_profile
        user.profile_visibility = payload.profile_visibility
        try:
            return self._repository.save(user)
        except IntegrityError as error:
            self._repository.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username is already taken.",
            ) from error

    def acknowledge_article_19_comment_rules(self, user: User) -> User:
        if user.article_19_comment_acknowledged_at is None:
            user.article_19_comment_acknowledged_at = datetime.now(UTC)
            return self._repository.save(user)
        return user

    def update_account_restriction(
        self,
        *,
        target_user_id: str,
        actor: ActorContext,
        account_status: AccountStatus,
        reason: str,
        suspended_until: datetime | None,
        internal_note: str | None,
    ) -> User:
        if target_user_id == actor.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admins cannot restrict their own account.",
            )

        target_user = self._repository.get_by_id(target_user_id)
        if target_user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        if (
            account_status == AccountStatus.SUSPENDED
            and suspended_until is not None
            and _ensure_aware(suspended_until) <= datetime.now(UTC)
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Suspension end time must be in the future.",
            )

        old_status = str(target_user.account_status)
        old_suspended_until = target_user.suspended_until
        updated_user = self._repository.update_account_restriction(
            target_user,
            account_status=account_status,
            reason=reason if account_status != AccountStatus.ACTIVE else None,
            suspended_until=suspended_until if account_status == AccountStatus.SUSPENDED else None,
            internal_note=internal_note if account_status != AccountStatus.ACTIVE else None,
            restricted_by_user_id=actor.user_id
            if account_status != AccountStatus.ACTIVE
            else None,
        )
        AuditLogRepository(self._repository.db).record(
            event_type=_restriction_event_type(account_status),
            actor_user_id=actor.user_id,
            target_user_id=updated_user.id,
            metadata_json={
                "old_account_status": old_status,
                "new_account_status": account_status.value,
                "old_suspended_until": old_suspended_until.isoformat()
                if old_suspended_until is not None
                else None,
                "suspended_until": updated_user.suspended_until.isoformat()
                if updated_user.suspended_until is not None
                else None,
                "reason": reason,
                "internal_note": internal_note,
            },
        )
        NotificationService(self._repository.db).notify_user_restriction_changed(
            user=updated_user
        )
        return updated_user

    def get_public_profile(self, handle: str) -> PublicUserProfileResponse:
        user = self._repository.get_by_public_handle(handle)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found.",
            )

        public_handle = user.username or f"user-{user.id[:8]}"
        is_private = user.profile_visibility == ProfileVisibility.PRIVATE
        return PublicUserProfileResponse(
            id=user.id,
            handle=public_handle,
            display_name=(
                user.display_name
                if user.show_display_name_on_profile and not is_private and user.display_name
                else public_handle
            ),
            avatar_url=user.avatar_url,
            username=user.username,
            email=user.email if user.show_email_on_profile and not is_private else None,
            state=user.state if user.show_location_on_profile and not is_private else None,
            district=(
                user.district if user.show_location_on_profile and not is_private else None
            ),
            preferred_languages=(
                user.preferred_languages
                if user.show_languages_on_profile and not is_private
                else []
            ),
            interest_topics=(
                user.interest_topics if user.show_topics_on_profile and not is_private else []
            ),
            participation_intent=(
                user.participation_intent
                if user.show_participation_intent_on_profile and not is_private
                else None
            ),
            help_note=user.help_note if user.show_help_note_on_profile and not is_private else None,
            profile_visibility=user.profile_visibility,
            platform_role=user.platform_role,
            issue_count=0
            if is_private
            else self._repository.count_public_issues_created_by(user),
            comment_count=0
            if is_private
            else self._repository.count_visible_comments_by(user),
            follower_count=0 if is_private else self._repository.count_followers(user),
            following_count=0 if is_private else self._repository.count_following(user),
            created_at=user.created_at,
            onboarding_completed_at=user.onboarding_completed_at,
        )

    def get_profile_relationship(
        self, *, viewer: User, handle: str
    ) -> ProfileRelationshipResponse:
        profile = self._get_followable_profile(handle)
        public_handle = profile.username or f"user-{profile.id[:8]}"
        return ProfileRelationshipResponse(
            handle=public_handle,
            is_following=self._repository.is_following(
                follower=viewer, followed=profile
            ),
            follower_count=self._repository.count_followers(profile),
            following_count=self._repository.count_following(profile),
        )

    def follow_profile(
        self, *, follower: User, handle: str
    ) -> ProfileRelationshipResponse:
        profile = self._get_followable_profile(handle)
        if profile.id == follower.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot follow your own profile.",
            )
        created = self._repository.follow(follower=follower, followed=profile)
        if created:
            NotificationService(self._repository.db).notify_profile_followed(
                followed_user=profile,
                follower=follower,
            )
        return self.get_profile_relationship(viewer=follower, handle=handle)

    def unfollow_profile(
        self, *, follower: User, handle: str
    ) -> ProfileRelationshipResponse:
        profile = self._get_followable_profile(handle)
        self._repository.unfollow(follower=follower, followed=profile)
        return self.get_profile_relationship(viewer=follower, handle=handle)

    def create_contact_request(
        self, *, requester: User, handle: str, payload: ProfileContactRequestCreate
    ) -> ProfileContactRequestResponse:
        recipient = self._get_followable_profile(handle)
        if recipient.id == requester.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot request contact with your own profile.",
            )

        existing_request = self._repository.get_pending_contact_request(
            requester=requester,
            recipient=recipient,
        )
        contact_request = self._repository.create_contact_request(
            requester=requester,
            recipient=recipient,
            message=payload.message,
        )
        if existing_request is None:
            NotificationService(self._repository.db).notify_profile_contact_requested(
                contact_request=contact_request,
                requester=requester,
            )
        return self._contact_request_response(contact_request, requester)

    def list_my_contact_requests(
        self, *, recipient: User, limit: int, offset: int
    ) -> ProfileContactRequestPageResponse:
        rows, total = self._repository.list_contact_requests_for_recipient(
            recipient=recipient, limit=limit, offset=offset
        )
        return ProfileContactRequestPageResponse(
            items=[
                self._contact_request_response(contact_request, requester)
                for contact_request, requester in rows
            ],
            total=total,
            limit=limit,
            offset=offset,
        )

    def _get_followable_profile(self, handle: str) -> User:
        profile = self._repository.get_by_public_handle(handle)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found.",
            )
        if profile.profile_visibility == ProfileVisibility.PRIVATE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This profile is private.",
            )
        return profile

    def _contact_request_response(
        self, contact_request, requester: User
    ) -> ProfileContactRequestResponse:
        requester_handle = requester.username or f"user-{requester.id[:8]}"
        return ProfileContactRequestResponse(
            id=contact_request.id,
            requester_user_id=contact_request.requester_user_id,
            recipient_user_id=contact_request.recipient_user_id,
            requester_handle=requester_handle,
            requester_display_name=(
                requester.display_name
                if requester.show_display_name_on_profile and requester.display_name
                else requester_handle
            ),
            requester_avatar_url=requester.avatar_url,
            status=str(contact_request.status),
            message=contact_request.message,
            created_at=contact_request.created_at,
            updated_at=contact_request.updated_at,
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

    @staticmethod
    def _ensure_username_can_change(user: User) -> None:
        if user.username_updated_at is None:
            return
        username_updated_at = user.username_updated_at
        if username_updated_at.tzinfo is None:
            username_updated_at = username_updated_at.replace(tzinfo=UTC)
        if username_updated_at <= datetime.now(UTC) - timedelta(days=30):
            return
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username can only be changed once every 30 days.",
        )


def _restriction_event_type(account_status: AccountStatus) -> str:
    if account_status == AccountStatus.SUSPENDED:
        return "user.suspended"
    if account_status == AccountStatus.BANNED:
        return "user.banned"
    return "user.restored"


def _ensure_aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value
