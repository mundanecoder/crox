from datetime import datetime

from pydantic import BaseModel, ConfigDict

from crox.notifications.models import NotificationType


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    notification_type: NotificationType
    title: str
    body: str
    href: str | None
    metadata_json: dict
    read_at: datetime | None
    created_at: datetime


class NotificationPageResponse(BaseModel):
    items: list[NotificationResponse]
    unread_count: int
    total: int
    limit: int
    offset: int
