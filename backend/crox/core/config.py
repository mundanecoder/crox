from dataclasses import dataclass, field
import os
from pathlib import Path


def _load_local_env_file(path: Path) -> None:
    if not path.is_file():
        return

    for line in path.read_text().splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def load_local_env() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    for path in [repo_root / ".env", repo_root / "backend" / ".env"]:
        _load_local_env_file(path)


def _split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "CROX_DATABASE_URL", "sqlite:///./backend/.data/crox.db"
        )
    )
    clerk_secret_key: str | None = field(
        default_factory=lambda: os.getenv("CLERK_SECRET_KEY")
    )
    clerk_webhook_secret: str | None = field(
        default_factory=lambda: os.getenv("CLERK_WEBHOOK_SECRET")
    )
    bootstrap_admin_emails: list[str] = field(
        default_factory=lambda: [
            email.lower()
            for email in _split_csv(os.getenv("CROX_BOOTSTRAP_ADMIN_EMAILS"))
        ]
    )
    clerk_authorized_parties: list[str] = field(
        default_factory=lambda: _split_csv(os.getenv("CLERK_AUTHORIZED_PARTIES"))
    )
    cors_origins: list[str] = field(
        default_factory=lambda: _split_csv(
            os.getenv("CROX_CORS_ORIGINS", "http://localhost:3000")
        )
    )


def get_settings() -> Settings:
    load_local_env()
    return Settings()
