from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from crox.audit_logs.repository import AuditLogRepository
from crox.authz.context import ActorContext
from crox.moderators.models import (
    ModeratorInvitation,
    ModeratorInvitationStatus,
)
from crox.moderators.repository import ModeratorRepository
from crox.moderators.schemas import (
    ModeratorInvitationAccept,
    ModeratorInvitationCreate,
    ModeratorInvitationReview,
)
from crox.notifications.service import NotificationService
from crox.users.models import PlatformRole
from crox.users.repository import UserRepository


class ModeratorService:
    def __init__(self, db: Session) -> None:
        self._repository = ModeratorRepository(db)

    def create_invitation(
        self,
        *,
        actor: ActorContext,
        payload: ModeratorInvitationCreate,
    ) -> ModeratorInvitation:
        invited_user = UserRepository(self._repository.db).get_by_email(payload.email)
        if invited_user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    "No Croxz account exists for this email. Ask the person to sign up "
                    "before sending an in-app moderator invite."
                ),
            )

        invitation = self._repository.create_invitation(
            email=payload.email,
            invited_user_id=invited_user.id,
            invited_by_admin_id=actor.user_id,
            state=payload.state,
            district=payload.district,
            topics=payload.topics,
            allowed_actions=[action.value for action in payload.allowed_actions],
            invitation_reason=payload.invitation_reason,
            admin_note=payload.admin_note,
            expires_at=payload.expires_at,
        )
        AuditLogRepository(self._repository.db).record(
            event_type="moderator.invitation_created",
            actor_user_id=actor.user_id,
            target_user_id=None,
            metadata_json={
                "moderator_invitation_id": invitation.id,
                "email": invitation.email,
                "invited_user_id": invited_user.id,
                "state": invitation.state,
                "district": invitation.district,
                "allowed_actions": invitation.allowed_actions,
            },
        )
        NotificationService(self._repository.db).notify_moderator_invitation_received(
            invitation=invitation,
            invited_user=invited_user,
        )
        AuditLogRepository(self._repository.db).record(
            event_type="moderator.invitation_notification_sent",
            actor_user_id=actor.user_id,
            target_user_id=invited_user.id,
            metadata_json={
                "moderator_invitation_id": invitation.id,
                "email": invitation.email,
            },
        )
        return invitation

    def list_invitations(self) -> list[ModeratorInvitation]:
        return self._repository.list_invitations()

    def get_invitation_for_actor(
        self,
        *,
        token: str,
        actor: ActorContext,
    ) -> ModeratorInvitation:
        invitation = self._require_invitation_by_token(token)
        self._ensure_invitation_can_be_accepted(invitation)
        self._ensure_invited_actor_matches(invitation, actor)
        return invitation

    def accept_invitation(
        self,
        *,
        token: str,
        actor: ActorContext,
        payload: ModeratorInvitationAccept,
    ) -> ModeratorInvitation:
        invitation = self._require_invitation_by_token(token)
        self._ensure_invitation_can_be_accepted(invitation)
        self._ensure_invited_actor_matches(invitation, actor)

        invitation.accepted_by_user_id = actor.user_id
        invitation.invited_user_id = actor.user_id
        invitation.accepted_at = datetime.now(UTC)
        invitation.acceptance_full_name = payload.full_name
        invitation.acceptance_location = payload.location
        invitation.acceptance_reason = payload.reason
        invitation.acceptance_experience = payload.experience
        invitation.acceptance_affiliation = payload.affiliation
        invitation.conflict_of_interest = payload.conflict_of_interest
        invitation.status = ModeratorInvitationStatus.ACCEPTED_PENDING_REVIEW
        saved_invitation = self._repository.save_invitation(invitation)
        AuditLogRepository(self._repository.db).record(
            event_type="moderator.invitation_accepted",
            actor_user_id=actor.user_id,
            target_user_id=actor.user_id,
            metadata_json={"moderator_invitation_id": saved_invitation.id},
        )
        NotificationService(self._repository.db).notify_moderator_invitation_accepted(
            invitation=saved_invitation,
        )
        return saved_invitation

    def review_invitation(
        self,
        *,
        invitation_id: str,
        actor: ActorContext,
        payload: ModeratorInvitationReview,
    ) -> ModeratorInvitation:
        invitation = self._repository.get_invitation_by_id(invitation_id)
        if invitation is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Moderator invitation not found.",
            )

        if payload.status == ModeratorInvitationStatus.APPROVED:
            self._approve_invitation(invitation=invitation, actor=actor, payload=payload)
        else:
            invitation.status = payload.status
            invitation.reviewed_by_admin_id = actor.user_id
            invitation.reviewed_at = datetime.now(UTC)
            invitation.review_reason = payload.review_reason

        saved_invitation = self._repository.save_invitation(invitation)
        AuditLogRepository(self._repository.db).record(
            event_type=f"moderator.invitation_{saved_invitation.status}",
            actor_user_id=actor.user_id,
            target_user_id=saved_invitation.accepted_by_user_id,
            metadata_json={
                "moderator_invitation_id": saved_invitation.id,
                "state": saved_invitation.state,
                "district": saved_invitation.district,
                "review_reason": saved_invitation.review_reason,
            },
        )
        NotificationService(self._repository.db).notify_moderator_invitation_reviewed(
            invitation=saved_invitation,
        )
        return saved_invitation

    def _approve_invitation(
        self,
        *,
        invitation: ModeratorInvitation,
        actor: ActorContext,
        payload: ModeratorInvitationReview,
    ) -> None:
        if invitation.status != ModeratorInvitationStatus.ACCEPTED_PENDING_REVIEW:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only accepted moderator invitations can be approved.",
            )
        if not invitation.accepted_by_user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invitation must be accepted before approval.",
            )

        user_repository = UserRepository(self._repository.db)
        accepted_user = user_repository.get_by_id(invitation.accepted_by_user_id)
        if accepted_user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Accepted user not found.",
            )

        if _role_rank(accepted_user.platform_role) < _role_rank(PlatformRole.MODERATOR):
            user_repository.update_platform_role(accepted_user, PlatformRole.MODERATOR)
        self._repository.create_assignment_from_invitation(
            invitation=invitation,
            user_id=accepted_user.id,
            assigned_by_admin_id=actor.user_id,
        )
        invitation.status = ModeratorInvitationStatus.APPROVED
        invitation.reviewed_by_admin_id = actor.user_id
        invitation.reviewed_at = datetime.now(UTC)
        invitation.review_reason = payload.review_reason

    def _require_invitation_by_token(self, token: str) -> ModeratorInvitation:
        invitation = self._repository.get_invitation_by_token(token.strip())
        if invitation is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Moderator invitation not found.",
            )
        return invitation

    def _ensure_invitation_can_be_accepted(
        self, invitation: ModeratorInvitation
    ) -> None:
        if invitation.status != ModeratorInvitationStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Moderator invitation is no longer pending.",
            )
        if invitation.expires_at is not None and invitation.expires_at <= datetime.now(UTC):
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="Moderator invitation has expired.",
            )

    def _ensure_invited_actor_matches(
        self,
        invitation: ModeratorInvitation,
        actor: ActorContext,
    ) -> None:
        user = UserRepository(self._repository.db).get_by_id(actor.user_id)
        if user is None or not user.email:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This invitation is not for the signed-in user.",
            )
        if user.email.strip().lower() != invitation.email.strip().lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This invitation is not for the signed-in user.",
            )


def _role_rank(role: PlatformRole) -> int:
    return {
        PlatformRole.NORMAL_USER: 0,
        PlatformRole.MODERATOR: 1,
        PlatformRole.SUPER_MODERATOR: 2,
        PlatformRole.ADMIN: 3,
        PlatformRole.SUPER_ADMIN: 4,
    }[role]
