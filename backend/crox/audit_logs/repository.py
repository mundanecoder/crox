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
