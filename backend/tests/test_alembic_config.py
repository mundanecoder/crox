import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

from alembic import command


class AlembicConfigTest(unittest.TestCase):
    def test_alembic_has_single_head_revision(self) -> None:
        config = Config("alembic.ini")
        script = ScriptDirectory.from_config(config)

        self.assertEqual(script.get_heads(), ["20260827_0008"])

    def test_initial_migration_creates_auth_foundation_tables(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "migration-test.db"
            database_url = f"sqlite:///{db_path}"
            config = Config("alembic.ini")

            with patch.dict("os.environ", {"CROX_DATABASE_URL": database_url}):
                command.upgrade(config, "head")

            engine = create_engine(database_url)
            try:
                tables = set(inspect(engine).get_table_names())
            finally:
                engine.dispose()

            self.assertIn("users", tables)
            self.assertIn("audit_logs", tables)
            self.assertIn("issue_requests", tables)
            self.assertIn("issues", tables)
            self.assertIn("role_permissions", tables)
            self.assertIn("alembic_version", tables)

            columns = {column["name"] for column in inspect(engine).get_columns("users")}
            self.assertIn("onboarding_completed_at", columns)
            self.assertIn("interest_topics", columns)

            issue_request_columns = {
                column["name"] for column in inspect(engine).get_columns("issue_requests")
            }
            self.assertIn("creator_user_id", issue_request_columns)
            self.assertIn("review_reason", issue_request_columns)
            self.assertIn("latitude", issue_request_columns)
            self.assertIn("longitude", issue_request_columns)
            self.assertIn("duplicate_check_status", issue_request_columns)
            self.assertIn("duplicate_filter_bits", issue_request_columns)
            self.assertIn("possible_duplicate_issue_request_id", issue_request_columns)
            self.assertIn("assigned_reviewer_user_id", issue_request_columns)

            issue_columns = {column["name"] for column in inspect(engine).get_columns("issues")}
            self.assertIn("source_issue_request_id", issue_columns)
            self.assertIn("slug", issue_columns)
            self.assertIn("approved_by_user_id", issue_columns)
            self.assertIn("latitude", issue_columns)
            self.assertIn("longitude", issue_columns)


if __name__ == "__main__":
    unittest.main()
