from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from crox.users.models import PlatformRole, User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_clerk_user_id(self, clerk_user_id: str) -> User | None:
        return self._db.scalar(
            select(User).where(User.clerk_user_id == clerk_user_id)
        )

    def get_by_id(self, user_id: str) -> User | None:
        return self._db.get(User, user_id)

    def list_all(self) -> list[User]:
        return list(self._db.scalars(select(User).order_by(User.email, User.created_at)))

    def list_reviewers(self) -> list[User]:
        return list(
            self._db.scalars(
                select(User)
                .where(User.platform_role.in_([PlatformRole.MODERATOR.value, PlatformRole.ADMIN.value]))
                .order_by(User.email, User.created_at)
            )
        )

    def list_page(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        platform_role: PlatformRole | None = None,
    ) -> tuple[list[User], int]:
        query = select(User)
        count_query = select(func.count()).select_from(User)
        filters = []

        normalized_search = search.strip() if search else ""
        if normalized_search:
            pattern = f"%{normalized_search.lower()}%"
            filters.append(
                or_(
                    func.lower(User.email).like(pattern),
                    func.lower(User.display_name).like(pattern),
                    func.lower(User.username).like(pattern),
                )
            )

        if platform_role is not None:
            filters.append(User.platform_role == platform_role.value)

        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        total = self._db.scalar(count_query) or 0
        users = list(
            self._db.scalars(
                query.order_by(User.email, User.created_at)
                .limit(limit)
                .offset(offset)
            )
        )
        return users, total

    def get_by_username(self, username: str) -> User | None:
        return self._db.scalar(
            select(User).where(func.lower(User.username) == username.lower())
        )

    def create_clerk_user(
        self,
        *,
        clerk_user_id: str,
        email: str | None,
        display_name: str | None,
        platform_role: PlatformRole = PlatformRole.NORMAL_USER,
    ) -> User:
        user = User(
            clerk_user_id=clerk_user_id,
            email=email,
            display_name=display_name,
            platform_role=platform_role,
        )
        self._db.add(user)
        self._db.flush()
        self._db.refresh(user)
        return user

    def update_platform_role(self, user: User, platform_role: PlatformRole) -> User:
        user.platform_role = platform_role
        self._db.add(user)
        self._db.flush()
        self._db.refresh(user)
        return user

    def delete(self, user: User) -> None:
        self._db.delete(user)
        self._db.flush()

    def save(self, user: User) -> User:
        self._db.add(user)
        self._db.flush()
        self._db.refresh(user)
        return user

    def rollback(self) -> None:
        self._db.rollback()
