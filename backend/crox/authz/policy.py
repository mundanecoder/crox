from crox.authz.features import AuthzAction, AuthzFeature
from crox.users.models import PlatformRole

PermissionTuple = tuple[AuthzFeature, AuthzAction]


DEFAULT_ROLE_PERMISSIONS: dict[PlatformRole, frozenset[PermissionTuple]] = {
    PlatformRole.NORMAL_USER: frozenset(
        {
            (AuthzFeature.ISSUE, AuthzAction.VIEW),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_OWN),
        }
    ),
    PlatformRole.MODERATOR: frozenset(
        {
            (AuthzFeature.ISSUE, AuthzAction.VIEW),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.CREATE),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_OWN),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.AUTO_APPROVE),
        }
    ),
    PlatformRole.SUPER_MODERATOR: frozenset(
        {
            (AuthzFeature.ISSUE, AuthzAction.VIEW),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.CREATE),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_OWN),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_QUEUE),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.REVIEW_ISSUE_REQUEST),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.ASSIGN_REVIEWER),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.AUTO_APPROVE),
            (AuthzFeature.MODERATION, AuthzAction.VIEW_QUEUE),
            (AuthzFeature.MODERATION, AuthzAction.REVIEW_ISSUE_REQUEST),
        }
    ),
    PlatformRole.ADMIN: frozenset(
        {
            (AuthzFeature.ISSUE, AuthzAction.VIEW),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.CREATE),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_OWN),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_QUEUE),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.REVIEW_ISSUE_REQUEST),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.ASSIGN_REVIEWER),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.AUTO_APPROVE),
            (AuthzFeature.MODERATION, AuthzAction.VIEW_QUEUE),
            (AuthzFeature.MODERATION, AuthzAction.REVIEW_ISSUE_REQUEST),
            (AuthzFeature.ADMIN, AuthzAction.MANAGE_ROLES),
            (AuthzFeature.ADMIN, AuthzAction.VIEW_AUDIT),
        }
    ),
    PlatformRole.SUPER_ADMIN: frozenset(
        {
            (AuthzFeature.ISSUE, AuthzAction.VIEW),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.CREATE),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_OWN),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_QUEUE),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.REVIEW_ISSUE_REQUEST),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.ASSIGN_REVIEWER),
            (AuthzFeature.ISSUE_REQUEST, AuthzAction.AUTO_APPROVE),
            (AuthzFeature.MODERATION, AuthzAction.VIEW_QUEUE),
            (AuthzFeature.MODERATION, AuthzAction.REVIEW_ISSUE_REQUEST),
            (AuthzFeature.ADMIN, AuthzAction.MANAGE_ROLES),
            (AuthzFeature.ADMIN, AuthzAction.VIEW_AUDIT),
        }
    ),
}

LOCKED_ROLE_PERMISSIONS: dict[PlatformRole, frozenset[PermissionTuple]] = {
    PlatformRole.ADMIN: frozenset({(AuthzFeature.ADMIN, AuthzAction.MANAGE_ROLES)}),
    PlatformRole.SUPER_ADMIN: frozenset({(AuthzFeature.ADMIN, AuthzAction.MANAGE_ROLES)}),
}


def permission_id(feature: AuthzFeature, action: AuthzAction) -> str:
    return f"{feature.value}:{action.value}"


def serialize_permissions(permissions: set[PermissionTuple] | frozenset[PermissionTuple]) -> list[str]:
    return sorted(permission_id(feature, action) for feature, action in permissions)


def known_permission_ids() -> set[str]:
    permissions: set[str] = set()
    for role_permissions in DEFAULT_ROLE_PERMISSIONS.values():
        permissions.update(serialize_permissions(role_permissions))
    return permissions


def parse_permission_id(value: str) -> PermissionTuple:
    try:
        feature_value, action_value = value.split(":", 1)
        return AuthzFeature(feature_value), AuthzAction(action_value)
    except ValueError as exc:
        raise ValueError(f"Unknown permission: {value}") from exc
