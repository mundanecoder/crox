from dataclasses import dataclass
from datetime import UTC, datetime

from crox.users.models import AccountStatus, PlatformRole, User


@dataclass(frozen=True, slots=True)
class ActorContext:
    user_id: str
    clerk_user_id: str
    platform_role: PlatformRole
    is_active: bool = True
    is_banned: bool = False
    account_status: AccountStatus = AccountStatus.ACTIVE
    suspended_until: datetime | None = None
    restriction_reason: str | None = None


def actor_context_from_user(user: User) -> ActorContext:
    account_status = AccountStatus(user.account_status)
    suspended_until = user.suspended_until
    if suspended_until is not None and suspended_until.tzinfo is None:
        suspended_until = suspended_until.replace(tzinfo=UTC)
    is_suspended_now = (
        account_status == AccountStatus.SUSPENDED
        and suspended_until is not None
        and suspended_until > datetime.now(UTC)
    )
    is_banned = account_status == AccountStatus.BANNED
    return ActorContext(
        user_id=user.id,
        clerk_user_id=user.clerk_user_id,
        platform_role=PlatformRole(user.platform_role),
        is_active=not is_suspended_now and not is_banned,
        is_banned=is_banned,
        account_status=account_status,
        suspended_until=suspended_until,
        restriction_reason=user.restriction_reason,
    )
