from datetime import UTC, datetime

from sqlalchemy import desc, func, select, update
from sqlalchemy.orm import Session

from crox.notifications.models import Notification, NotificationType


class NotificationRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    @property
    def db(self) -> Session:
        return self._db

    def create(
        self,
        *,
        user_id: str,
        notification_type: NotificationType,
        title: str,
        body: str,
        href: str | None,
        metadata_json: dict,
    ) -> Notification:
        notification = Notification(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            body=body,
            href=href,
            metadata_json=metadata_json,
        )
        self._db.add(notification)
        self._db.flush()
        self._db.refresh(notification)
        return notification

    def list_for_user(
        self,
        *,
        user_id: str,
        limit: int,
        offset: int,
    ) -> tuple[list[Notification], int, int]:
        total = (
            self._db.scalar(
                select(func.count()).select_from(Notification).where(
                    Notification.user_id == user_id
                )
            )
            or 0
        )
        unread_count = (
            self._db.scalar(
                select(func.count()).select_from(Notification).where(
                    Notification.user_id == user_id,
                    Notification.read_at.is_(None),
                )
            )
            or 0
        )
        items = list(
            self._db.scalars(
                select(Notification)
                .where(Notification.user_id == user_id)
                .order_by(desc(Notification.created_at))
                .limit(limit)
                .offset(offset)
            )
        )
        return items, total, unread_count

    def get_for_user(self, *, notification_id: str, user_id: str) -> Notification | None:
        return self._db.scalar(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
        )

    def mark_read(self, notification: Notification) -> Notification:
        if notification.read_at is None:
            notification.read_at = datetime.now(UTC)
            self._db.add(notification)
            self._db.flush()
            self._db.refresh(notification)
        return notification

    def mark_all_read(self, *, user_id: str) -> None:
        self._db.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.read_at.is_(None))
            .values(read_at=datetime.now(UTC))
        )
        self._db.flush()
