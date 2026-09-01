from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from crox.core.config import get_settings
from crox.core.database import Base, normalize_database_url

from crox.authz import models as authz_models  # noqa: F401
from crox.audit_logs import models as audit_log_models  # noqa: F401
from crox.issue_requests import models as issue_request_models  # noqa: F401
from crox.issues import models as issue_models  # noqa: F401
from crox.news import models as news_models  # noqa: F401
from crox.participation import models as participation_models  # noqa: F401
from crox.users import models as user_models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_database_url() -> str:
    return normalize_database_url(get_settings().database_url)


def run_migrations_offline() -> None:
    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    config_section = config.get_section(config.config_ini_section) or {}
    config_section["sqlalchemy.url"] = get_database_url()
    connectable = engine_from_config(
        config_section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
