import unittest

from crox.issue_requests.models import (
    IssueRequestAttachmentEventType,
    IssueRequestAttachmentStatus,
    IssueRequestAttachmentVisibility,
    IssueRequestEvidenceReasonCode,
    IssueRequestEvidenceType,
    IssueRequestStorageCleanupStatus,
    is_valid_attachment_state,
)


class EvidenceLifecycleFoundationTest(unittest.TestCase):
    def test_evidence_lifecycle_enum_values_are_canonical(self) -> None:
        self.assertEqual(
            {status.value for status in IssueRequestAttachmentStatus},
            {
                "pending_review",
                "approved",
                "rejected",
                "hidden",
                "removal_requested",
                "removed",
                "cancelled",
            },
        )
        self.assertEqual(
            {visibility.value for visibility in IssueRequestAttachmentVisibility},
            {"private", "public", "hidden"},
        )
        self.assertEqual(
            {cleanup_status.value for cleanup_status in IssueRequestStorageCleanupStatus},
            {"pending", "scheduled", "completed", "failed"},
        )
        self.assertEqual(
            {reason_code.value for reason_code in IssueRequestEvidenceReasonCode},
            {
                "privacy_risk",
                "personal_information",
                "wrong_document",
                "duplicate_evidence",
                "misleading_context",
                "copyright_complaint",
                "illegal_content",
                "abusive_content",
                "irrelevant_evidence",
                "fabricated_or_unverifiable",
                "safety_risk",
                "user_requested_removal",
            },
        )
        self.assertEqual(
            {evidence_type.value for evidence_type in IssueRequestEvidenceType},
            {
                "official_document",
                "government_link",
                "news_article",
                "photo",
                "video",
                "user_statement",
                "complaint_reference",
                "court_order",
                "notice",
                "receipt",
                "other",
            },
        )
        self.assertEqual(
            {event_type.value for event_type in IssueRequestAttachmentEventType},
            {
                "evidence_uploaded",
                "evidence_type_updated",
                "evidence_deleted_before_review",
                "evidence_replacement_created",
                "evidence_approved",
                "evidence_rejected",
                "evidence_hidden",
                "evidence_removal_requested",
                "evidence_removal_denied",
                "evidence_restored",
                "evidence_removed",
                "evidence_emergency_hidden",
                "evidence_force_removed",
            },
        )

    def test_evidence_status_visibility_validation_accepts_valid_states(self) -> None:
        valid_pairs = [
            ("pending_review", "private"),
            ("approved", "public"),
            ("rejected", "private"),
            ("hidden", "hidden"),
            ("removal_requested", "public"),
            ("removal_requested", "hidden"),
            ("removed", "hidden"),
            ("cancelled", "hidden"),
        ]

        for status, visibility in valid_pairs:
            with self.subTest(status=status, visibility=visibility):
                self.assertTrue(
                    is_valid_attachment_state(
                        status=status,
                        visibility=visibility,
                    )
                )

    def test_evidence_status_visibility_validation_rejects_invalid_states(self) -> None:
        invalid_pairs = [
            ("pending_review", "public"),
            ("approved", "private"),
            ("rejected", "public"),
            ("hidden", "public"),
            ("removed", "public"),
            ("removed", "private"),
            ("cancelled", "public"),
            ("cancelled", "private"),
        ]

        for status, visibility in invalid_pairs:
            with self.subTest(status=status, visibility=visibility):
                self.assertFalse(
                    is_valid_attachment_state(
                        status=status,
                        visibility=visibility,
                    )
                )


if __name__ == "__main__":
    unittest.main()
