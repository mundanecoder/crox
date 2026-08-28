from dataclasses import dataclass

from crox.users.models import PlatformRole, User


@dataclass(frozen=True, slots=True)
class ActorContext:
    user_id: str
    clerk_user_id: str
    platform_role: PlatformRole
    is_active: bool = True
    is_banned: bool = False


def actor_context_from_user(user: User) -> ActorContext:
    return ActorContext(
        user_id=user.id,
        clerk_user_id=user.clerk_user_id,
        platform_role=PlatformRole(user.platform_role),
    )
