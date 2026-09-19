import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

from alembic import command


class AlembicConfigTest(unittest.TestCase):
    def test_alembic_has_single_head_revision(self) -> None:
        config = Config("alembic.ini")
        script = ScriptDirectory.from_config(config)

        self.assertEqual(script.get_heads(), ["20260919_0057"])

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
            self.assertIn("issue_request_attachments", tables)
            self.assertIn("issue_request_attachment_events", tables)
            self.assertIn("issue_video_update_reports", tables)
            self.assertIn("alembic_version", tables)

            columns = {column["name"] for column in inspect(engine).get_columns("users")}
            self.assertIn("onboarding_completed_at", columns)
            self.assertIn("interest_topics", columns)
            self.assertIn("participation_intents", columns)
            self.assertIn("profession", columns)
            self.assertIn("avatar_url", columns)
            self.assertIn("username_updated_at", columns)
            self.assertIn("show_display_name_on_profile", columns)
            self.assertIn("show_email_on_profile", columns)
            self.assertIn("show_location_on_profile", columns)
            self.assertIn("show_languages_on_profile", columns)
            self.assertIn("show_topics_on_profile", columns)
            self.assertIn("show_participation_intent_on_profile", columns)
            self.assertIn("show_help_note_on_profile", columns)
            self.assertIn("profile_visibility", columns)
            self.assertIn("article_19_comment_acknowledged_at", columns)
            self.assertIn("account_status", columns)
            self.assertIn("suspended_until", columns)
            self.assertIn("restriction_reason", columns)
            self.assertIn("restriction_note", columns)
            self.assertIn("restricted_by_user_id", columns)
            self.assertIn("restricted_at", columns)
            self.assertIn("video_upload_paused_until", columns)
            self.assertIn("video_upload_blocked_at", columns)
            self.assertIn("video_upload_restriction_reason", columns)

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
            self.assertIn("duplicate_of_issue_id", issue_request_columns)
            self.assertIn("duplicate_redirected_at", issue_request_columns)
            self.assertIn("state", issue_request_columns)
            self.assertIn("district", issue_request_columns)
            self.assertIn("pending_state", issue_request_columns)
            self.assertIn("pending_district", issue_request_columns)
            self.assertIn("assigned_reviewer_user_id", issue_request_columns)
            self.assertIn("pending_title", issue_request_columns)
            self.assertIn("pending_description", issue_request_columns)
            self.assertIn("pending_topic", issue_request_columns)
            self.assertIn("room_type", issue_request_columns)
            self.assertIn("room_intent", issue_request_columns)
            self.assertIn("pending_room_type", issue_request_columns)
            self.assertIn("pending_room_intent", issue_request_columns)
            self.assertIn("issue_type", issue_request_columns)
            self.assertIn("short_summary", issue_request_columns)
            self.assertIn("urgency_level", issue_request_columns)
            self.assertIn("why_now", issue_request_columns)
            self.assertIn("public_interest_reason", issue_request_columns)
            self.assertIn("ownership_mode", issue_request_columns)
            self.assertIn("comments_policy", issue_request_columns)
            self.assertIn("evidence_policy", issue_request_columns)
            self.assertIn("clips_policy", issue_request_columns)
            self.assertIn("creator_identity_policy", issue_request_columns)
            self.assertIn("affected_groups", issue_request_columns)
            self.assertIn("affected_scope", issue_request_columns)
            self.assertIn("impact_started_at", issue_request_columns)
            self.assertIn("is_recurring", issue_request_columns)
            self.assertIn("responsible_parties", issue_request_columns)
            self.assertIn("prior_complaint_reference", issue_request_columns)
            self.assertIn("official_document_note", issue_request_columns)
            self.assertIn("desired_outcomes", issue_request_columns)
            self.assertIn("first_public_action", issue_request_columns)
            self.assertIn("supporting_links", issue_request_columns)
            self.assertIn("pending_issue_type", issue_request_columns)
            self.assertIn("pending_short_summary", issue_request_columns)
            self.assertIn("pending_urgency_level", issue_request_columns)
            self.assertIn("pending_why_now", issue_request_columns)
            self.assertIn("pending_public_interest_reason", issue_request_columns)
            self.assertIn("pending_ownership_mode", issue_request_columns)
            self.assertIn("pending_comments_policy", issue_request_columns)
            self.assertIn("pending_evidence_policy", issue_request_columns)
            self.assertIn("pending_clips_policy", issue_request_columns)
            self.assertIn("pending_creator_identity_policy", issue_request_columns)
            self.assertIn("pending_affected_groups", issue_request_columns)
            self.assertIn("pending_affected_scope", issue_request_columns)
            self.assertIn("pending_impact_started_at", issue_request_columns)
            self.assertIn("pending_is_recurring", issue_request_columns)
            self.assertIn("pending_responsible_parties", issue_request_columns)
            self.assertIn("pending_prior_complaint_reference", issue_request_columns)
            self.assertIn("pending_official_document_note", issue_request_columns)
            self.assertIn("pending_desired_outcomes", issue_request_columns)
            self.assertIn("pending_first_public_action", issue_request_columns)
            self.assertIn("pending_supporting_links", issue_request_columns)
            self.assertIn("pending_update_created_at", issue_request_columns)
            self.assertIn("retention_status", issue_request_columns)
            self.assertIn("tombstoned_at", issue_request_columns)
            self.assertIn("tombstoned_by_user_id", issue_request_columns)
            self.assertIn("tombstone_actor_role", issue_request_columns)
            self.assertIn("tombstone_reason", issue_request_columns)
            self.assertIn("show_creator_name", issue_request_columns)
            self.assertIn("pending_show_creator_name", issue_request_columns)

            issue_columns = {column["name"] for column in inspect(engine).get_columns("issues")}
            self.assertIn("source_issue_request_id", issue_columns)
            self.assertIn("slug", issue_columns)
            self.assertIn("approved_by_user_id", issue_columns)
            self.assertIn("latitude", issue_columns)
            self.assertIn("longitude", issue_columns)
            self.assertIn("state", issue_columns)
            self.assertIn("district", issue_columns)
            self.assertIn("room_type", issue_columns)
            self.assertIn("room_intent", issue_columns)
            self.assertIn("issue_type", issue_columns)
            self.assertIn("short_summary", issue_columns)
            self.assertIn("urgency_level", issue_columns)
            self.assertIn("why_now", issue_columns)
            self.assertIn("public_interest_reason", issue_columns)
            self.assertIn("ownership_mode", issue_columns)
            self.assertIn("comments_policy", issue_columns)
            self.assertIn("evidence_policy", issue_columns)
            self.assertIn("clips_policy", issue_columns)
            self.assertIn("creator_identity_policy", issue_columns)
            self.assertIn("affected_groups", issue_columns)
            self.assertIn("affected_scope", issue_columns)
            self.assertIn("impact_started_at", issue_columns)
            self.assertIn("is_recurring", issue_columns)
            self.assertIn("responsible_parties", issue_columns)
            self.assertIn("prior_complaint_reference", issue_columns)
            self.assertIn("official_document_note", issue_columns)
            self.assertIn("desired_outcomes", issue_columns)
            self.assertIn("first_public_action", issue_columns)
            self.assertIn("supporting_links", issue_columns)
            self.assertIn("watcher_count", issue_columns)
            self.assertIn("affected_count", issue_columns)
            self.assertIn("primary_image_storage_key", issue_columns)
            self.assertIn("primary_image_file_name", issue_columns)
            self.assertIn("primary_image_content_type", issue_columns)
            self.assertIn("show_creator_name", issue_columns)
            self.assertIn("signal_window_ends_at", issue_columns)

            self.assertIn("issue_room_watches", tables)
            self.assertIn("issue_room_affected_markers", tables)
            self.assertIn("issue_comments", tables)
            self.assertIn("issue_reports", tables)
            self.assertIn("issue_comment_reports", tables)
            issue_report_columns = {
                column["name"]
                for column in inspect(engine).get_columns("issue_reports")
            }
            self.assertIn("status", issue_report_columns)
            self.assertIn("reviewed_by_user_id", issue_report_columns)
            self.assertIn("review_reason", issue_report_columns)
            self.assertIn("reviewed_at", issue_report_columns)
            self.assertIn("news_articles", tables)
            self.assertIn("notifications", tables)
            self.assertIn("profile_follows", tables)
            self.assertIn("profile_contact_requests", tables)
            self.assertIn("participation_policy_versions", tables)
            self.assertIn("participation_allowance_policies", tables)
            self.assertIn("participation_profiles", tables)
            self.assertIn("participation_accounts", tables)
            self.assertIn("moderator_invitations", tables)
            self.assertIn("moderator_assignments", tables)
            self.assertIn("user_capability_grants", tables)

            capability_grant_columns = {
                column["name"]
                for column in inspect(engine).get_columns("user_capability_grants")
            }
            self.assertIn("user_id", capability_grant_columns)
            self.assertIn("capability", capability_grant_columns)
            self.assertIn("scope_type", capability_grant_columns)
            self.assertIn("granted_by_admin_id", capability_grant_columns)
            self.assertIn("revoked_at", capability_grant_columns)
            self.assertIn("participation_ledger_entries", tables)

            news_columns = {
                column["name"] for column in inspect(engine).get_columns("news_articles")
            }
            self.assertIn("image_url", news_columns)
            self.assertIn("detailed_summary", news_columns)
            self.assertIn("issue_comment_supports", tables)
            self.assertIn("issue_evidence_supports", tables)
            self.assertIn("issue_challenges", tables)
            self.assertIn("issue_help_applications", tables)
            self.assertIn("issue_help_assignments", tables)
            self.assertIn("issue_signals", tables)
            self.assertIn("issue_video_updates", tables)

            video_update_columns = {
                column["name"]
                for column in inspect(engine).get_columns("issue_video_updates")
            }
            self.assertIn("issue_id", video_update_columns)
            self.assertIn("creator_user_id", video_update_columns)
            self.assertIn("title", video_update_columns)
            self.assertIn("video_storage_key", video_update_columns)
            self.assertIn("raw_object_key", video_update_columns)
            self.assertIn("processed_object_key", video_update_columns)
            self.assertIn("thumbnail_object_key", video_update_columns)
            self.assertIn("safety_frame_object_keys", video_update_columns)
            self.assertIn("cdn_url", video_update_columns)
            self.assertIn("video_width", video_update_columns)
            self.assertIn("video_height", video_update_columns)
            self.assertIn("duration_seconds", video_update_columns)
            self.assertIn("source_size_bytes", video_update_columns)
            self.assertIn("processed_size_bytes", video_update_columns)
            self.assertIn("status", video_update_columns)
            self.assertIn("moderation_status", video_update_columns)
            self.assertIn("moderation_reason", video_update_columns)
            self.assertIn("processing_error", video_update_columns)
            self.assertIn("published_at", video_update_columns)
            self.assertIn("report_escalated_at", video_update_columns)
            self.assertIn("report_escalation_reason", video_update_columns)
            self.assertIn("report_escalation_count", video_update_columns)

            attachment_columns = {
                column["name"]
                for column in inspect(engine).get_columns("issue_request_attachments")
            }
            self.assertIn("issue_request_id", attachment_columns)
            self.assertIn("uploader_user_id", attachment_columns)
            self.assertIn("attachment_type", attachment_columns)
            self.assertIn("storage_key", attachment_columns)
            self.assertIn("replaces_evidence_id", attachment_columns)
            self.assertIn("status", attachment_columns)
            self.assertIn("visibility", attachment_columns)
            self.assertIn("evidence_type", attachment_columns)
            self.assertIn("storage_cleanup_status", attachment_columns)
            self.assertIn("removal_reason_code", attachment_columns)
            self.assertIn("removed_at", attachment_columns)
            self.assertIn("removed_by_user_id", attachment_columns)
            self.assertIn("internal_reason", attachment_columns)
            self.assertIn("public_reason", attachment_columns)
            self.assertIn("support_count", attachment_columns)
            self.assertIn("reviewed_by_user_id", attachment_columns)
            self.assertIn("reviewed_at", attachment_columns)

            attachment_event_column_details = {
                column["name"]: column
                for column in inspect(engine).get_columns(
                    "issue_request_attachment_events"
                )
            }
            attachment_event_columns = set(attachment_event_column_details)
            self.assertIn("event_id", attachment_event_columns)
            self.assertIn("event_type", attachment_event_columns)
            self.assertIn("request_id", attachment_event_columns)
            self.assertIn("room_id", attachment_event_columns)
            self.assertIn("evidence_id", attachment_event_columns)
            self.assertIn("actor_id", attachment_event_columns)
            self.assertIn("actor_role", attachment_event_columns)
            self.assertIn("from_status", attachment_event_columns)
            self.assertIn("to_status", attachment_event_columns)
            self.assertIn("from_visibility", attachment_event_columns)
            self.assertIn("to_visibility", attachment_event_columns)
            self.assertIn("reason_code", attachment_event_columns)
            self.assertIn("internal_reason", attachment_event_columns)
            self.assertIn("public_reason", attachment_event_columns)
            self.assertIn("metadata_json", attachment_event_columns)
            self.assertIn("created_at", attachment_event_columns)
            self.assertFalse(attachment_event_column_details["actor_id"]["nullable"])

            comment_columns = {
                column["name"]
                for column in inspect(engine).get_columns("issue_comments")
            }
            self.assertIn("issue_id", comment_columns)
            self.assertIn("author_user_id", comment_columns)
            self.assertIn("parent_comment_id", comment_columns)
            self.assertIn("body", comment_columns)
            self.assertIn("status", comment_columns)
            self.assertIn("support_count", comment_columns)
            self.assertIn("reviewed_by_user_id", comment_columns)
            self.assertIn("idempotency_key", comment_columns)
            self.assertIn("request_fingerprint", comment_columns)

            challenge_columns = {
                column["name"]
                for column in inspect(engine).get_columns("issue_challenges")
            }
            self.assertIn("issue_id", challenge_columns)
            self.assertIn("challenger_user_id", challenge_columns)
            self.assertIn("reason", challenge_columns)
            self.assertIn("details", challenge_columns)
            self.assertIn("evidence_note", challenge_columns)
            self.assertIn("status", challenge_columns)
            self.assertIn("reviewed_by_user_id", challenge_columns)

            help_application_columns = {
                column["name"]
                for column in inspect(engine).get_columns("issue_help_applications")
            }
            self.assertIn("issue_id", help_application_columns)
            self.assertIn("applicant_user_id", help_application_columns)
            self.assertIn("help_type", help_application_columns)
            self.assertIn("credential_note", help_application_columns)
            self.assertIn("status", help_application_columns)

            help_assignment_columns = {
                column["name"]
                for column in inspect(engine).get_columns("issue_help_assignments")
            }
            self.assertIn("issue_id", help_assignment_columns)
            self.assertIn("helper_user_id", help_assignment_columns)
            self.assertIn("help_type", help_assignment_columns)
            self.assertIn("source_application_id", help_assignment_columns)
            self.assertIn("status", help_assignment_columns)

    def test_issue_request_retention_migration_backfills_existing_rows(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "retention-migration-test.db"
            database_url = f"sqlite:///{db_path}"
            config = Config("alembic.ini")

            with patch.dict("os.environ", {"CROX_DATABASE_URL": database_url}):
                command.upgrade(config, "20260919_0055")

            engine = create_engine(database_url)
            try:
                with engine.begin() as connection:
                    connection.execute(
                        text(
                            """
                            INSERT INTO users (
                                id,
                                clerk_user_id,
                                platform_role,
                                created_at,
                                updated_at,
                                show_email_on_profile,
                                show_location_on_profile,
                                show_languages_on_profile,
                                show_topics_on_profile,
                                show_participation_intent_on_profile,
                                show_help_note_on_profile,
                                profile_visibility,
                                account_status,
                                show_display_name_on_profile
                            )
                            VALUES (
                                'user_existing',
                                'clerk_existing',
                                'normal_user',
                                CURRENT_TIMESTAMP,
                                CURRENT_TIMESTAMP,
                                0,
                                1,
                                1,
                                1,
                                1,
                                1,
                                'public',
                                'active',
                                1
                            )
                            """
                        )
                    )
                    connection.execute(
                        text(
                            """
                            INSERT INTO issue_requests (
                                id,
                                creator_user_id,
                                title,
                                description,
                                topic,
                                scope,
                                location,
                                evidence_note,
                                status,
                                created_at,
                                updated_at,
                                show_creator_name,
                                ownership_mode,
                                comments_policy,
                                evidence_policy,
                                clips_policy,
                                creator_identity_policy,
                                room_type,
                                room_intent
                            )
                            VALUES (
                                'request_existing',
                                'user_existing',
                                'Existing request',
                                'Existing request before retention migration.',
                                'roads',
                                'District',
                                'Barpeta, Assam',
                                '',
                                'submitted',
                                CURRENT_TIMESTAMP,
                                CURRENT_TIMESTAMP,
                                0,
                                'public_issue',
                                'public_open',
                                'approved_contributors',
                                'approved_contributors',
                                'show_creator',
                                'issue',
                                'action_needed'
                            )
                            """
                        )
                    )
            finally:
                engine.dispose()

            with patch.dict("os.environ", {"CROX_DATABASE_URL": database_url}):
                command.upgrade(config, "head")

            engine = create_engine(database_url)
            try:
                with engine.begin() as connection:
                    existing = connection.execute(
                        text(
                            """
                            SELECT retention_status,
                                   tombstoned_at,
                                   tombstoned_by_user_id,
                                   tombstone_reason
                            FROM issue_requests
                            WHERE id = 'request_existing'
                            """
                        )
                    ).mappings().one()
                    self.assertEqual(existing["retention_status"], "active")
                    self.assertIsNone(existing["tombstoned_at"])
                    self.assertIsNone(existing["tombstoned_by_user_id"])
                    self.assertIsNone(existing["tombstone_reason"])

                    connection.execute(
                        text(
                            """
                            INSERT INTO issue_requests (
                                id,
                                creator_user_id,
                                title,
                                description,
                                topic,
                                scope,
                                location,
                                evidence_note,
                                status,
                                created_at,
                                updated_at,
                                show_creator_name,
                                ownership_mode,
                                comments_policy,
                                evidence_policy,
                                clips_policy,
                                creator_identity_policy,
                                room_type,
                                room_intent
                            )
                            VALUES (
                                'request_new',
                                'user_existing',
                                'New request',
                                'New request after retention migration.',
                                'roads',
                                'District',
                                'Barpeta, Assam',
                                '',
                                'submitted',
                                CURRENT_TIMESTAMP,
                                CURRENT_TIMESTAMP,
                                0,
                                'public_issue',
                                'public_open',
                                'approved_contributors',
                                'approved_contributors',
                                'show_creator',
                                'issue',
                                'action_needed'
                            )
                            """
                        )
                    )
                    created = connection.execute(
                        text(
                            """
                            SELECT retention_status
                            FROM issue_requests
                            WHERE id = 'request_new'
                            """
                        )
                    ).scalar_one()
                    self.assertEqual(created, "active")
            finally:
                engine.dispose()

    def test_evidence_lifecycle_migration_backfills_existing_attachment_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "migration-backfill-test.db"
            database_url = f"sqlite:///{db_path}"
            config = Config("alembic.ini")

            with patch.dict("os.environ", {"CROX_DATABASE_URL": database_url}):
                command.upgrade(config, "20260917_0051")

            engine = create_engine(database_url)
            try:
                with engine.begin() as connection:
                    connection.execute(
                        text(
                            """
                            INSERT INTO issue_request_attachments (
                                id,
                                issue_request_id,
                                uploader_user_id,
                                attachment_type,
                                file_name,
                                content_type,
                                size_bytes,
                                storage_key,
                                status
                            )
                            VALUES
                                (
                                    'att_submitted',
                                    'request_1',
                                    'user_1',
                                    'image',
                                    'submitted.jpg',
                                    'image/jpeg',
                                    100,
                                    'issue-requests/request_1/submitted.jpg',
                                    'submitted'
                                ),
                                (
                                    'att_approved',
                                    'request_1',
                                    'user_1',
                                    'image',
                                    'approved.jpg',
                                    'image/jpeg',
                                    100,
                                    'issue-requests/request_1/approved.jpg',
                                    'approved'
                                ),
                                (
                                    'att_rejected',
                                    'request_1',
                                    'user_1',
                                    'document',
                                    'rejected.pdf',
                                    'application/pdf',
                                    100,
                                    'issue-requests/request_1/rejected.pdf',
                                    'rejected'
                                )
                            """
                        )
                    )

                with patch.dict("os.environ", {"CROX_DATABASE_URL": database_url}):
                    command.upgrade(config, "head")

                with engine.connect() as connection:
                    rows = {
                        row.id: row
                        for row in connection.execute(
                            text(
                                """
                                SELECT
                                    id,
                                    status,
                                    visibility,
                                    evidence_type,
                                    storage_cleanup_status
                                FROM issue_request_attachments
                                """
                            )
                        )
                    }
            finally:
                engine.dispose()

        self.assertEqual(rows["att_submitted"].status, "pending_review")
        self.assertEqual(rows["att_submitted"].visibility, "private")
        self.assertEqual(rows["att_approved"].status, "approved")
        self.assertEqual(rows["att_approved"].visibility, "public")
        self.assertEqual(rows["att_rejected"].status, "rejected")
        self.assertEqual(rows["att_rejected"].visibility, "private")
        for row in rows.values():
            self.assertEqual(row.evidence_type, "other")
            self.assertEqual(row.storage_cleanup_status, "pending")

    def test_evidence_lifecycle_migration_downgrades_existing_attachment_rows(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "migration-downgrade-test.db"
            database_url = f"sqlite:///{db_path}"
            config = Config("alembic.ini")

            with patch.dict("os.environ", {"CROX_DATABASE_URL": database_url}):
                command.upgrade(config, "20260917_0051")

            engine = create_engine(database_url)
            try:
                with engine.begin() as connection:
                    connection.execute(
                        text(
                            """
                            INSERT INTO issue_request_attachments (
                                id,
                                issue_request_id,
                                uploader_user_id,
                                attachment_type,
                                file_name,
                                content_type,
                                size_bytes,
                                storage_key,
                                status
                            )
                            VALUES
                                (
                                    'att_submitted',
                                    'request_1',
                                    'user_1',
                                    'image',
                                    'submitted.jpg',
                                    'image/jpeg',
                                    100,
                                    'issue-requests/request_1/submitted.jpg',
                                    'submitted'
                                ),
                                (
                                    'att_approved',
                                    'request_1',
                                    'user_1',
                                    'image',
                                    'approved.jpg',
                                    'image/jpeg',
                                    100,
                                    'issue-requests/request_1/approved.jpg',
                                    'approved'
                                ),
                                (
                                    'att_rejected',
                                    'request_1',
                                    'user_1',
                                    'document',
                                    'rejected.pdf',
                                    'application/pdf',
                                    100,
                                    'issue-requests/request_1/rejected.pdf',
                                    'rejected'
                                )
                            """
                        )
                    )

                with patch.dict("os.environ", {"CROX_DATABASE_URL": database_url}):
                    command.upgrade(config, "head")
                    command.downgrade(config, "20260917_0051")

                with engine.connect() as connection:
                    columns = {
                        column["name"]
                        for column in inspect(engine).get_columns(
                            "issue_request_attachments"
                        )
                    }
                    rows = {
                        row.id: row.status
                        for row in connection.execute(
                            text("SELECT id, status FROM issue_request_attachments")
                        )
                    }
            finally:
                engine.dispose()

        self.assertNotIn("visibility", columns)
        self.assertNotIn("evidence_type", columns)
        self.assertEqual(rows["att_submitted"], "submitted")
        self.assertEqual(rows["att_approved"], "approved")
        self.assertEqual(rows["att_rejected"], "rejected")


if __name__ == "__main__":
    unittest.main()
