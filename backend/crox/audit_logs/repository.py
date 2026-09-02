from sqlalchemy import select
from sqlalchemy.orm import Session

from crox.audit_logs.models import AuditLog


class AuditLogRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def record(
        self,
        *,
        event_type: str,
        actor_user_id: str,
        target_user_id: str | None,
        metadata_json: dict,
    ) -> AuditLog:
        event = AuditLog(
            event_type=event_type,
            actor_user_id=actor_user_id,
            target_user_id=target_user_id,
            metadata_json=metadata_json,
        )
        self._db.add(event)
        self._db.flush()
        return event

    def list_target_events(
        self,
        *,
        target_user_id: str,
        event_types: set[str],
        limit: int,
    ) -> list[AuditLog]:
        return list(
            self._db.scalars(
                select(AuditLog)
                .where(
                    AuditLog.target_user_id == target_user_id,
                    AuditLog.event_type.in_(event_types),
                )
                .order_by(AuditLog.created_at.desc())
                .limit(limit)
            )
        )
