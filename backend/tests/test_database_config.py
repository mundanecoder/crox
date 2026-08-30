import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from crox.core.config import Settings, load_local_env
from crox.core.database import normalize_database_url


class DatabaseConfigTest(unittest.TestCase):
    def test_postgres_url_is_normalized_for_psycopg_driver(self) -> None:
        url = "postgres://user:pass@example.com:5432/defaultdb?sslmode=require"

        self.assertEqual(
            normalize_database_url(url),
            "postgresql+psycopg://user:pass@example.com:5432/defaultdb?sslmode=require",
        )

    def test_postgresql_url_is_normalized_for_psycopg_driver(self) -> None:
        url = "postgresql://user:pass@example.com:5432/defaultdb?sslmode=require"

        self.assertEqual(
            normalize_database_url(url),
            "postgresql+psycopg://user:pass@example.com:5432/defaultdb?sslmode=require",
        )

    def test_driver_specific_url_is_left_unchanged(self) -> None:
        url = "postgresql+psycopg://user:pass@example.com:5432/defaultdb"

        self.assertEqual(normalize_database_url(url), url)

    def test_local_env_loader_does_not_override_existing_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir)
            backend_dir = repo_root / "backend"
            backend_dir.mkdir()
            (backend_dir / ".env").write_text(
                "CROX_DATABASE_URL=postgres://from-file\n"
                "CROX_CORS_ORIGINS=http://localhost:3000\n"
            )

            config_path = Path(__file__).resolve().parents[1] / "crox" / "core" / "config.py"
            fake_config_path = repo_root / "backend" / "crox" / "core" / "config.py"

            with patch("crox.core.config.Path") as path_cls:
                path_cls.return_value = fake_config_path
                with patch.dict(
                    "os.environ",
                    {"CROX_DATABASE_URL": "sqlite:///already-set.db"},
                    clear=True,
                ):
                    _ = config_path
                    load_local_env()

                    import os

                    self.assertEqual(
                        os.environ["CROX_DATABASE_URL"], "sqlite:///already-set.db"
                    )
                    self.assertEqual(
                        os.environ["CROX_CORS_ORIGINS"], "http://localhost:3000"
                    )

    def test_settings_reads_crox_upstash_redis_env_names(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "CROX_UPSTASH_REDIS_REST_URL": "https://cheerful-primate.upstash.io",
                "CROX_UPSTASH_REDIS_REST_TOKEN": "secret-token",
                "CROX_DISCUSSION_COMMENT_LIMIT": "12",
                "CROX_DISCUSSION_COMMENT_WINDOW_SECONDS": "3600",
            },
            clear=True,
        ):
            settings = Settings()

        self.assertEqual(
            settings.upstash_redis_rest_url,
            "https://cheerful-primate.upstash.io",
        )
        self.assertEqual(settings.upstash_redis_rest_token, "secret-token")
        self.assertEqual(settings.discussion_comment_limit, 12)
        self.assertEqual(settings.discussion_comment_window_seconds, 3600)


if __name__ == "__main__":
    unittest.main()
