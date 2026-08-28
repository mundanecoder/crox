import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from crox.core.config import load_local_env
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


if __name__ == "__main__":
    unittest.main()
