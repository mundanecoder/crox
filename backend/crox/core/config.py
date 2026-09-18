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


def _get_int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _get_bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_str_env(name: str, default: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value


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
    storage_provider: str = field(
        default_factory=lambda: os.getenv("CROX_STORAGE_PROVIDER", "local")
    )
    private_storage_provider: str = field(
        default_factory=lambda: os.getenv(
            "CROX_PRIVATE_STORAGE_PROVIDER",
            os.getenv("CROX_STORAGE_PROVIDER", "local"),
        )
    )
    private_storage_bucket_name: str | None = field(
        default_factory=lambda: os.getenv(
            "CROX_PRIVATE_STORAGE_BUCKET_NAME",
            os.getenv("CROX_B2_BUCKET_NAME"),
        )
    )
    private_storage_endpoint_url: str | None = field(
        default_factory=lambda: os.getenv(
            "CROX_PRIVATE_STORAGE_ENDPOINT_URL",
            os.getenv("CROX_B2_ENDPOINT_URL"),
        )
    )
    private_storage_key_id: str | None = field(
        default_factory=lambda: os.getenv(
            "CROX_PRIVATE_STORAGE_KEY_ID",
            os.getenv("CROX_B2_KEY_ID"),
        )
    )
    private_storage_application_key: str | None = field(
        default_factory=lambda: os.getenv(
            "CROX_PRIVATE_STORAGE_APPLICATION_KEY",
            os.getenv("CROX_B2_APPLICATION_KEY"),
        )
    )
    private_storage_region: str | None = field(
        default_factory=lambda: os.getenv("CROX_PRIVATE_STORAGE_REGION")
    )
    public_storage_provider: str | None = field(
        default_factory=lambda: os.getenv("CROX_PUBLIC_STORAGE_PROVIDER")
    )
    public_storage_bucket_name: str | None = field(
        default_factory=lambda: os.getenv("CROX_PUBLIC_STORAGE_BUCKET_NAME")
    )
    public_storage_endpoint_url: str | None = field(
        default_factory=lambda: os.getenv("CROX_PUBLIC_STORAGE_ENDPOINT_URL")
    )
    public_storage_key_id: str | None = field(
        default_factory=lambda: os.getenv("CROX_PUBLIC_STORAGE_KEY_ID")
    )
    public_storage_application_key: str | None = field(
        default_factory=lambda: os.getenv("CROX_PUBLIC_STORAGE_APPLICATION_KEY")
    )
    public_storage_region: str | None = field(
        default_factory=lambda: os.getenv("CROX_PUBLIC_STORAGE_REGION")
    )
    public_storage_base_url: str | None = field(
        default_factory=lambda: os.getenv("CROX_PUBLIC_STORAGE_BASE_URL")
    )
    b2_bucket_name: str | None = field(
        default_factory=lambda: os.getenv("CROX_B2_BUCKET_NAME")
    )
    b2_endpoint_url: str | None = field(
        default_factory=lambda: os.getenv("CROX_B2_ENDPOINT_URL")
    )
    b2_key_id: str | None = field(default_factory=lambda: os.getenv("CROX_B2_KEY_ID"))
    b2_application_key: str | None = field(
        default_factory=lambda: os.getenv("CROX_B2_APPLICATION_KEY")
    )
    video_cdn_base_url: str | None = field(
        default_factory=lambda: os.getenv("CROX_VIDEO_CDN_BASE_URL")
    )
    upstash_redis_rest_url: str | None = field(
        default_factory=lambda: os.getenv("CROX_UPSTASH_REDIS_REST_URL")
    )
    upstash_redis_rest_token: str | None = field(
        default_factory=lambda: os.getenv("CROX_UPSTASH_REDIS_REST_TOKEN")
    )
    discussion_comment_limit: int = field(
        default_factory=lambda: _get_int_env("CROX_DISCUSSION_COMMENT_LIMIT", 30)
    )
    discussion_comment_window_seconds: int = field(
        default_factory=lambda: _get_int_env(
            "CROX_DISCUSSION_COMMENT_WINDOW_SECONDS",
            86400,
        )
    )
    azure_openai_endpoint: str | None = field(
        default_factory=lambda: os.getenv("CROX_AZURE_OPENAI_ENDPOINT")
    )
    azure_openai_api_key: str | None = field(
        default_factory=lambda: os.getenv("CROX_AZURE_OPENAI_API_KEY")
    )
    azure_openai_deployment: str | None = field(
        default_factory=lambda: os.getenv("CROX_AZURE_OPENAI_DEPLOYMENT")
    )
    azure_openai_api_version: str = field(
        default_factory=lambda: _get_str_env(
            "CROX_AZURE_OPENAI_API_VERSION",
            "2024-12-01-preview",
        )
    )
    exa_api_key: str | None = field(
        default_factory=lambda: os.getenv("CROX_EXA_API_KEY")
        or os.getenv("CROX_EXA_api_key")
    )
    tavily_api_key: str | None = field(
        default_factory=lambda: os.getenv("CROX_TAVILY_API_KEY")
    )
    brave_search_api_key: str | None = field(
        default_factory=lambda: os.getenv("CROX_BRAVE_SEARCH_API_KEY")
    )
    duckduckgo_news_enabled: bool = field(
        default_factory=lambda: _get_bool_env("CROX_DUCKDUCKGO_NEWS_ENABLED", True)
    )
    frontend_base_url: str = field(
        default_factory=lambda: _get_str_env(
            "CROX_FRONTEND_BASE_URL",
            "http://localhost:3000",
        )
    )
    smtp_host: str | None = field(default_factory=lambda: os.getenv("CROX_SMTP_HOST"))
    smtp_port: int = field(default_factory=lambda: _get_int_env("CROX_SMTP_PORT", 587))
    smtp_username: str | None = field(
        default_factory=lambda: os.getenv("CROX_SMTP_USERNAME")
    )
    smtp_password: str | None = field(
        default_factory=lambda: os.getenv("CROX_SMTP_PASSWORD")
    )
    smtp_from_email: str | None = field(
        default_factory=lambda: os.getenv("CROX_SMTP_FROM_EMAIL")
    )
    smtp_starttls: bool = field(
        default_factory=lambda: _get_bool_env("CROX_SMTP_STARTTLS", True)
    )


def get_settings() -> Settings:
    load_local_env()
    return Settings()
