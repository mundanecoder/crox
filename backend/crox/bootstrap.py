from collections.abc import Callable

from sqlalchemy.orm import Session

from crox.authz.repository import RolePermissionRepository
from crox.participation.service import ParticipationService


def seed_database(session_factory: Callable[[], Session]) -> None:
    with session_factory() as db:
        RolePermissionRepository(db).seed_defaults_if_empty()
        ParticipationService(db).ensure_policy_catalog()
        db.commit()
