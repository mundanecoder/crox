from collections.abc import Generator
from pathlib import Path

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgres://"):
        return "postgresql+psycopg://" + database_url.removeprefix("postgres://")
    if database_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + database_url.removeprefix("postgresql://")
    return database_url


def create_engine_and_sessionmaker(database_url: str) -> tuple[Engine, sessionmaker[Session]]:
    database_url = normalize_database_url(database_url)
    if database_url.startswith("sqlite:///"):
        db_path = database_url.removeprefix("sqlite:///")
        if db_path and db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    engine = create_engine(database_url, connect_args=connect_args)
    return engine, sessionmaker(bind=engine, autocommit=False, autoflush=False)


def create_all_for_tests(engine: Engine) -> None:
    from crox.authz import models as authz_models  # noqa: F401
    from crox.audit_logs import models as audit_log_models  # noqa: F401
    from crox.capabilities import models as capability_models  # noqa: F401
    from crox.issue_requests import models as issue_request_models  # noqa: F401
    from crox.issues import models as issue_models  # noqa: F401
    from crox.moderators import models as moderator_models  # noqa: F401
    from crox.news import models as news_models  # noqa: F401
    from crox.notifications import models as notification_models  # noqa: F401
    from crox.participation import models as participation_models  # noqa: F401
    from crox.users import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db(request: Request) -> Generator[Session, None, None]:
    session_factory = request.app.state.db_session_factory
    db = session_factory()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
