import argparse

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from crox.core.config import get_settings
from crox.core.database import create_engine_and_sessionmaker


def alembic_config() -> Config:
    return Config("alembic.ini")


def check_database() -> None:
    settings = get_settings()
    engine, _ = create_engine_and_sessionmaker(settings.database_url)
    try:
        with engine.connect() as connection:
            result = connection.execute(text("select 1")).scalar()
        if result != 1:
            raise RuntimeError("Database check returned an unexpected result.")
        print("database connection ok")
    finally:
        engine.dispose()


def init_database() -> None:
    command.upgrade(alembic_config(), "head")
    print("database migrated to head")


def current_revision() -> None:
    command.current(alembic_config(), verbose=True)


def stamp_head() -> None:
    command.stamp(alembic_config(), "head")
    print("database stamped at head")


def main() -> None:
    parser = argparse.ArgumentParser(description="Crox database utilities.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("check", help="Verify database connectivity.")
    subparsers.add_parser("init", help="Run Alembic migrations to head.")
    subparsers.add_parser("current", help="Show the current Alembic revision.")
    subparsers.add_parser("stamp-head", help="Mark an existing schema as current.")
    args = parser.parse_args()

    if args.command == "check":
        check_database()
    elif args.command == "init":
        init_database()
    elif args.command == "current":
        current_revision()
    elif args.command == "stamp-head":
        stamp_head()


if __name__ == "__main__":
    main()
