from datetime import UTC, datetime
from secrets import token_urlsafe

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from crox.moderators.models import (
    ModeratorAction,
    ModeratorAssignment,
    ModeratorAssignmentStatus,
    ModeratorInvitation,
    ModeratorInvitationStatus,
)


class ModeratorRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    @property
    def db(self) -> Session:
        return self._db

    def create_invitation(
        self,
        *,
        email: str,
        invited_user_id: str | None,
        invited_by_admin_id: str,
        state: str,
        district: str | None,
        topics: list[str],
        allowed_actions: list[str],
        invitation_reason: str,
        admin_note: str | None,
        expires_at: datetime | None,
    ) -> ModeratorInvitation:
        invitation = ModeratorInvitation(
            token=token_urlsafe(32),
            email=email,
            invited_user_id=invited_user_id,
            invited_by_admin_id=invited_by_admin_id,
            state=state,
            district=district,
            topics=topics,
            allowed_actions=allowed_actions,
            invitation_reason=invitation_reason,
            admin_note=admin_note,
            expires_at=expires_at,
        )
        self._db.add(invitation)
        self._db.flush()
        self._db.refresh(invitation)
        return invitation

    def list_invitations(self) -> list[ModeratorInvitation]:
        return list(
            self._db.scalars(
                select(ModeratorInvitation).order_by(desc(ModeratorInvitation.created_at))
            )
        )

    def get_invitation_by_id(self, invitation_id: str) -> ModeratorInvitation | None:
        return self._db.get(ModeratorInvitation, invitation_id)

    def get_invitation_by_token(self, token: str) -> ModeratorInvitation | None:
        return self._db.scalar(
            select(ModeratorInvitation).where(ModeratorInvitation.token == token)
        )

    def create_assignment_from_invitation(
        self,
        *,
        invitation: ModeratorInvitation,
        user_id: str,
        assigned_by_admin_id: str,
    ) -> ModeratorAssignment:
        assignment = ModeratorAssignment(
            user_id=user_id,
            assigned_by_admin_id=assigned_by_admin_id,
            source_invitation_id=invitation.id,
            state=invitation.state,
            district=invitation.district,
            topics=invitation.topics or [],
            allowed_actions=invitation.allowed_actions or [],
            starts_at=datetime.now(UTC),
            expires_at=invitation.expires_at,
        )
        self._db.add(assignment)
        self._db.flush()
        self._db.refresh(assignment)
        return assignment

    def create_direct_assignment(
        self,
        *,
        user_id: str,
        assigned_by_admin_id: str,
        state: str,
        district: str | None,
        topics: list[str],
        allowed_actions: list[str],
        expires_at: datetime | None,
    ) -> ModeratorAssignment:
        assignment = ModeratorAssignment(
            user_id=user_id,
            assigned_by_admin_id=assigned_by_admin_id,
            source_invitation_id=None,
            state=state,
            district=district,
            topics=topics,
            allowed_actions=allowed_actions,
            starts_at=datetime.now(UTC),
            expires_at=expires_at,
        )
        self._db.add(assignment)
        self._db.flush()
        self._db.refresh(assignment)
        return assignment

    def remove_active_assignments_for_user(self, user_id: str) -> list[ModeratorAssignment]:
        assignments = self.list_active_assignments_for_user(user_id)
        for assignment in assignments:
            assignment.status = ModeratorAssignmentStatus.REMOVED
            self._db.add(assignment)
        self._db.flush()
        return assignments

    def list_active_assignments_for_user(self, user_id: str) -> list[ModeratorAssignment]:
        now = datetime.now(UTC)
        return list(
            self._db.scalars(
                select(ModeratorAssignment).where(
                    ModeratorAssignment.user_id == user_id,
                    ModeratorAssignment.status == ModeratorAssignmentStatus.ACTIVE,
                    ModeratorAssignment.starts_at <= now,
                    (
                        ModeratorAssignment.expires_at.is_(None)
                        | (ModeratorAssignment.expires_at > now)
                    ),
                )
            )
        )

    def can_user_perform_in_state(
        self,
        *,
        user_id: str,
        action: ModeratorAction,
        state: str,
        district: str | None = None,
        topic: str | None = None,
    ) -> bool:
        normalized_state = _normalize_scope_text(state)
        normalized_district = _normalize_scope_text(district)
        normalized_topic = _normalize_scope_text(topic)
        for assignment in self.list_active_assignments_for_user(user_id):
            if action.value not in (assignment.allowed_actions or []):
                continue
            if _normalize_scope_text(assignment.state) != normalized_state:
                continue
            if assignment.district and _normalize_scope_text(assignment.district) != normalized_district:
                continue
            topics = {_normalize_scope_text(value) for value in assignment.topics or []}
            if topics and normalized_topic not in topics:
                continue
            return True
        return False

    def save_invitation(self, invitation: ModeratorInvitation) -> ModeratorInvitation:
        self._db.add(invitation)
        self._db.flush()
        self._db.refresh(invitation)
        return invitation


def _normalize_scope_text(value: str | None) -> str:
    return (value or "").strip().lower()
