from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from crox.authz.features import AuthzAction, AuthzFeature
from crox.authz.models import RolePermission
from crox.authz.policy import DEFAULT_ROLE_PERMISSIONS, PermissionTuple
from crox.users.models import PlatformRole


class RolePermissionRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_by_role(self, role: PlatformRole) -> frozenset[PermissionTuple]:
        self._seed_defaults_if_empty()
        rows = list(
            self._db.scalars(
                select(RolePermission).where(RolePermission.platform_role == role.value)
            )
        )
        return frozenset(
            (AuthzFeature(row.feature), AuthzAction(row.action)) for row in rows
        )

    def list_all(self) -> dict[PlatformRole, frozenset[PermissionTuple]]:
        return {role: self.list_by_role(role) for role in PlatformRole}

    def role_has_permission(
        self, role: PlatformRole, feature: AuthzFeature, action: AuthzAction
    ) -> bool:
        return (feature, action) in self.list_by_role(role)

    def replace_role_permissions(
        self, role: PlatformRole, permissions: set[PermissionTuple]
    ) -> frozenset[PermissionTuple]:
        self._seed_defaults_if_empty()
        self._db.execute(
            delete(RolePermission).where(RolePermission.platform_role == role.value)
        )
        for feature, action in sorted(
            permissions, key=lambda item: (item[0].value, item[1].value)
        ):
            self._db.add(
                RolePermission(
                    platform_role=role.value,
                    feature=feature.value,
                    action=action.value,
                )
            )
        self._db.flush()
        return frozenset(permissions)

    def _seed_defaults_if_empty(self) -> None:
        has_rows = self._db.scalar(select(RolePermission.id).limit(1)) is not None
        if has_rows:
            return

        for role, role_permissions in DEFAULT_ROLE_PERMISSIONS.items():
            for feature, action in sorted(
                role_permissions, key=lambda item: (item[0].value, item[1].value)
            ):
                self._db.add(
                    RolePermission(
                        platform_role=role.value,
                        feature=feature.value,
                        action=action.value,
                    )
                )
        self._db.flush()
