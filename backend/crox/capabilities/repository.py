from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from crox.capabilities.models import (
    CapabilityScopeType,
    UserCapability,
    UserCapabilityGrant,
)
from crox.issues.models import Issue


class CapabilityRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_active_capability_values_for_users(
        self, user_ids: list[str]
    ) -> dict[str, list[str]]:
        if not user_ids:
            return {}
        now = datetime.now(UTC)
        grants = self._db.scalars(
            select(UserCapabilityGrant).where(
                UserCapabilityGrant.user_id.in_(user_ids),
                UserCapabilityGrant.revoked_at.is_(None),
                (
                    UserCapabilityGrant.expires_at.is_(None)
                    | (UserCapabilityGrant.expires_at > now)
                ),
            )
        )
        result = {user_id: [] for user_id in user_ids}
        for grant in grants:
            capabilities = result.setdefault(grant.user_id, [])
            if grant.capability not in capabilities:
                capabilities.append(grant.capability)
        return result

    def list_active_grants_for_users(
        self, user_ids: list[str]
    ) -> dict[str, list[UserCapabilityGrant]]:
        if not user_ids:
            return {}
        now = datetime.now(UTC)
        grants = self._db.scalars(
            select(UserCapabilityGrant)
            .where(
                UserCapabilityGrant.user_id.in_(user_ids),
                UserCapabilityGrant.revoked_at.is_(None),
                (
                    UserCapabilityGrant.expires_at.is_(None)
                    | (UserCapabilityGrant.expires_at > now)
                ),
            )
            .order_by(UserCapabilityGrant.created_at.desc())
        )
        result = {user_id: [] for user_id in user_ids}
        for grant in grants:
            result.setdefault(grant.user_id, []).append(grant)
        return result

    def get_active_global_grant(
        self, *, user_id: str, capability: UserCapability
    ) -> UserCapabilityGrant | None:
        return self.get_active_grant(
            user_id=user_id,
            capability=capability,
            scope_type=CapabilityScopeType.GLOBAL,
        )

    def get_active_grant(
        self,
        *,
        user_id: str,
        capability: UserCapability,
        scope_type: CapabilityScopeType,
        state: str | None = None,
        district: str | None = None,
        issue_id: str | None = None,
    ) -> UserCapabilityGrant | None:
        now = datetime.now(UTC)
        query = select(UserCapabilityGrant).where(
            UserCapabilityGrant.user_id == user_id,
            UserCapabilityGrant.capability == capability.value,
            UserCapabilityGrant.scope_type == scope_type.value,
            UserCapabilityGrant.revoked_at.is_(None),
            (
                UserCapabilityGrant.expires_at.is_(None)
                | (UserCapabilityGrant.expires_at > now)
            ),
        )
        if scope_type == CapabilityScopeType.STATE:
            query = query.where(
                UserCapabilityGrant.state == _normalize_scope_text(state)
            )
        elif scope_type == CapabilityScopeType.DISTRICT:
            query = query.where(
                UserCapabilityGrant.state == _normalize_scope_text(state),
                UserCapabilityGrant.district == _normalize_scope_text(district),
            )
        elif scope_type == CapabilityScopeType.ISSUE:
            query = query.where(UserCapabilityGrant.issue_id == issue_id)
        return self._db.scalar(query)

    def set_grant(
        self,
        *,
        user_id: str,
        capability: UserCapability,
        enabled: bool,
        admin_user_id: str,
        reason: str,
        expires_at: datetime | None,
        scope_type: CapabilityScopeType = CapabilityScopeType.GLOBAL,
        state: str | None = None,
        district: str | None = None,
        issue_id: str | None = None,
    ) -> UserCapabilityGrant | None:
        state = _normalize_scope_text(state) or None
        district = _normalize_scope_text(district) or None
        active_grant = self.get_active_grant(
            user_id=user_id,
            capability=capability,
            scope_type=scope_type,
            state=state,
            district=district,
            issue_id=issue_id,
        )
        now = datetime.now(UTC)
        if not enabled:
            if active_grant is None:
                return None
            active_grant.revoked_at = now
            active_grant.revoked_by_admin_id = admin_user_id
            active_grant.revoke_reason = reason
            self._db.add(active_grant)
            self._db.flush()
            self._db.refresh(active_grant)
            return active_grant

        if active_grant is not None:
            active_grant.reason = reason
            active_grant.expires_at = expires_at
            self._db.add(active_grant)
            self._db.flush()
            self._db.refresh(active_grant)
            return active_grant

        grant = UserCapabilityGrant(
            user_id=user_id,
            capability=capability.value,
            scope_type=scope_type.value,
            state=state,
            district=district,
            issue_id=issue_id,
            granted_by_admin_id=admin_user_id,
            reason=reason,
            expires_at=expires_at,
        )
        self._db.add(grant)
        self._db.flush()
        self._db.refresh(grant)
        return grant

    def revoke_active_grants(
        self,
        *,
        user_id: str,
        capability: UserCapability,
        admin_user_id: str,
        reason: str,
    ) -> list[UserCapabilityGrant]:
        now = datetime.now(UTC)
        grants = list(
            self._db.scalars(
                select(UserCapabilityGrant).where(
                    UserCapabilityGrant.user_id == user_id,
                    UserCapabilityGrant.capability == capability.value,
                    UserCapabilityGrant.revoked_at.is_(None),
                    (
                        UserCapabilityGrant.expires_at.is_(None)
                        | (UserCapabilityGrant.expires_at > now)
                    ),
                )
            )
        )
        for grant in grants:
            grant.revoked_at = now
            grant.revoked_by_admin_id = admin_user_id
            grant.revoke_reason = reason
            self._db.add(grant)
        self._db.flush()
        return grants

    def set_global_grant(
        self,
        *,
        user_id: str,
        capability: UserCapability,
        enabled: bool,
        admin_user_id: str,
        reason: str,
        expires_at: datetime | None,
    ) -> UserCapabilityGrant | None:
        return self.set_grant(
            user_id=user_id,
            capability=capability,
            enabled=enabled,
            admin_user_id=admin_user_id,
            reason=reason,
            expires_at=expires_at,
            scope_type=CapabilityScopeType.GLOBAL,
        )

    def can_user_create_video_for_issue(self, *, user_id: str, issue: Issue) -> bool:
        if self.get_active_global_grant(
            user_id=user_id,
            capability=UserCapability.ISSUE_VIDEO_CREATE,
        ):
            return True
        if self.get_active_grant(
            user_id=user_id,
            capability=UserCapability.ISSUE_VIDEO_CREATE,
            scope_type=CapabilityScopeType.STATE,
            state=issue.state,
        ):
            return True
        if self.get_active_grant(
            user_id=user_id,
            capability=UserCapability.ISSUE_VIDEO_CREATE,
            scope_type=CapabilityScopeType.DISTRICT,
            state=issue.state,
            district=issue.district,
        ):
            return True
        if self.get_active_grant(
            user_id=user_id,
            capability=UserCapability.ISSUE_VIDEO_CREATE,
            scope_type=CapabilityScopeType.ISSUE,
            issue_id=issue.id,
        ):
            return True
        return False


def _normalize_scope_text(value: str | None) -> str:
    return (value or "").strip().lower()
