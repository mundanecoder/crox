import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from crox.core.database import create_all_for_tests
from crox.issue_requests.evidence_transitions import (
    EvidenceTransitionCommand,
    EvidenceTransitionContext,
    apply_evidence_transition,
)
from crox.issue_requests.models import (
    IssueRequest,
    IssueRequestAttachment,
    IssueRequestAttachmentEvent,
    IssueRequestAttachmentEventType,
    IssueRequestAttachmentStatus,
    IssueRequestAttachmentType,
    IssueRequestAttachmentVisibility,
    IssueRequestEvidenceReasonCode,
    IssueRequestTombstoneReason,
)
from crox.issue_requests.repository import IssueRequestRepository
from crox.users.models import User


class EvidenceEventPersistenceTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self._tmpdir.name) / "evidence-events.db"
        self.engine = create_engine(f"sqlite:///{db_path}")
        create_all_for_tests(self.engine)
        self.db = Session(self.engine)
        self.user = User(
            clerk_user_id="user_1",
            email="user@example.com",
            platform_role="normal_user",
        )
        self.moderator = User(
            clerk_user_id="moderator_1",
            email="moderator@example.com",
            platform_role="moderator",
        )
        self.db.add_all([self.user, self.moderator])
        self.db.flush()
        self.issue_request = IssueRequest(
            creator_user_id=self.user.id,
            title="Evidence event issue",
            description="Events must be recorded for evidence lifecycle changes.",
            topic="roads",
            scope="Locality",
            location="Hatigaon, Assam",
            evidence_note="",
        )
        self.db.add(self.issue_request)
        self.db.flush()
        self.repository = IssueRequestRepository(self.db)

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()
        self._tmpdir.cleanup()

    def test_initial_attachment_creation_records_uploaded_event(self) -> None:
        attachment = self.repository.create_attachment(
            issue_request_id=self.issue_request.id,
            uploader_user_id=self.user.id,
            actor_role="normal_user",
            attachment_type=IssueRequestAttachmentType.IMAGE,
            file_name="road.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            storage_key=f"issue-requests/{self.issue_request.id}/road.jpg",
        )

        events = self.repository.list_attachment_events(attachment_id=attachment.id)

        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.event_type, IssueRequestAttachmentEventType.EVIDENCE_UPLOADED)
        self.assertEqual(event.evidence_id, attachment.id)
        self.assertEqual(event.request_id, self.issue_request.id)
        self.assertEqual(event.actor_id, self.user.id)
        self.assertEqual(event.actor_role, "normal_user")
        self.assertIsNone(event.from_status)
        self.assertEqual(event.to_status, IssueRequestAttachmentStatus.PENDING_REVIEW)
        self.assertIsNone(event.from_visibility)
        self.assertEqual(event.to_visibility, IssueRequestAttachmentVisibility.PRIVATE)

    def test_transition_records_event_with_from_and_to_state(self) -> None:
        attachment = self.repository.create_attachment(
            issue_request_id=self.issue_request.id,
            uploader_user_id=self.user.id,
            attachment_type=IssueRequestAttachmentType.IMAGE,
            file_name="review.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            storage_key=f"issue-requests/{self.issue_request.id}/review.jpg",
        )

        apply_evidence_transition(
            attachment=attachment,
            command=EvidenceTransitionCommand.REJECT,
            context=EvidenceTransitionContext(
                actor_id=self.moderator.id,
                actor_role="moderator",
                review_reason="Not relevant.",
            ),
            record_event=self.repository.record_attachment_event,
        )

        events = self.repository.list_attachment_events(attachment_id=attachment.id)
        self.assertEqual(
            [event.event_type for event in events],
            [
                IssueRequestAttachmentEventType.EVIDENCE_UPLOADED,
                IssueRequestAttachmentEventType.EVIDENCE_REJECTED,
            ],
        )
        review_event = events[1]
        self.assertEqual(review_event.from_status, IssueRequestAttachmentStatus.PENDING_REVIEW)
        self.assertEqual(review_event.to_status, IssueRequestAttachmentStatus.REJECTED)
        self.assertEqual(review_event.from_visibility, IssueRequestAttachmentVisibility.PRIVATE)
        self.assertEqual(review_event.to_visibility, IssueRequestAttachmentVisibility.PRIVATE)
        self.assertEqual(review_event.actor_id, self.moderator.id)
        self.assertEqual(review_event.actor_role, "moderator")

    def test_transition_event_records_reason_fields_and_removal_metadata(self) -> None:
        attachment = IssueRequestAttachment(
            issue_request_id=self.issue_request.id,
            uploader_user_id=self.user.id,
            attachment_type=IssueRequestAttachmentType.IMAGE,
            file_name="remove.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            storage_key=f"issue-requests/{self.issue_request.id}/remove.jpg",
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            public_reason="Uploader requested removal.",
        )
        self.db.add(attachment)
        self.db.flush()
        now = datetime(2026, 9, 18, 13, 0, tzinfo=UTC)

        apply_evidence_transition(
            attachment=attachment,
            command=EvidenceTransitionCommand.APPROVE_REMOVAL,
            context=EvidenceTransitionContext(
                actor_id=self.moderator.id,
                actor_role="super_moderator",
                reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
                internal_reason="Removal is justified.",
                public_reason="Removed after review.",
                now=now,
            ),
            record_event=self.repository.record_attachment_event,
        )

        events = self.repository.list_attachment_events(attachment_id=attachment.id)
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.event_type, IssueRequestAttachmentEventType.EVIDENCE_REMOVED)
        self.assertEqual(event.reason_code, IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL)
        self.assertEqual(event.internal_reason, "Removal is justified.")
        self.assertEqual(event.public_reason, "Removed after review.")
        self.assertEqual(event.metadata_json["removed_at"], now.isoformat())
        self.assertEqual(event.metadata_json["removed_by_user_id"], self.moderator.id)
        self.assertEqual(event.metadata_json["storage_cleanup_status"], "pending")

    def test_bulk_review_records_one_event_per_transitioned_attachment(self) -> None:
        first = self.repository.create_attachment(
            issue_request_id=self.issue_request.id,
            uploader_user_id=self.user.id,
            attachment_type=IssueRequestAttachmentType.IMAGE,
            file_name="first.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            storage_key=f"issue-requests/{self.issue_request.id}/first.jpg",
        )
        second = self.repository.create_attachment(
            issue_request_id=self.issue_request.id,
            uploader_user_id=self.user.id,
            attachment_type=IssueRequestAttachmentType.IMAGE,
            file_name="second.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            storage_key=f"issue-requests/{self.issue_request.id}/second.jpg",
        )
        already_approved = IssueRequestAttachment(
            issue_request_id=self.issue_request.id,
            uploader_user_id=self.user.id,
            attachment_type=IssueRequestAttachmentType.IMAGE,
            file_name="approved.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            storage_key=f"issue-requests/{self.issue_request.id}/approved.jpg",
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        )
        self.db.add(already_approved)
        self.db.flush()

        self.repository.review_submitted_attachments(
            issue_request_id=self.issue_request.id,
            status=IssueRequestAttachmentStatus.APPROVED,
            reviewer_user_id=self.moderator.id,
            reviewer_actor_role="moderator",
            reviewed_at=datetime(2026, 9, 18, 14, 0, tzinfo=UTC),
            review_reason="Verified.",
        )

        first_events = self.repository.list_attachment_events(attachment_id=first.id)
        second_events = self.repository.list_attachment_events(attachment_id=second.id)
        already_approved_events = self.repository.list_attachment_events(
            attachment_id=already_approved.id
        )
        self.assertEqual(
            {event.event_type for event in first_events},
            {
                IssueRequestAttachmentEventType.EVIDENCE_UPLOADED,
                IssueRequestAttachmentEventType.EVIDENCE_APPROVED,
            },
        )
        self.assertEqual(
            {event.event_type for event in second_events},
            {
                IssueRequestAttachmentEventType.EVIDENCE_UPLOADED,
                IssueRequestAttachmentEventType.EVIDENCE_APPROVED,
            },
        )
        self.assertEqual(len(first_events), 2)
        self.assertEqual(len(second_events), 2)
        self.assertEqual(already_approved_events, [])

    def test_rollback_reverts_transition_and_event(self) -> None:
        attachment = self.repository.create_attachment(
            issue_request_id=self.issue_request.id,
            uploader_user_id=self.user.id,
            attachment_type=IssueRequestAttachmentType.IMAGE,
            file_name="rollback.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            storage_key=f"issue-requests/{self.issue_request.id}/rollback.jpg",
        )
        attachment_id = attachment.id
        self.db.commit()

        apply_evidence_transition(
            attachment=attachment,
            command=EvidenceTransitionCommand.APPROVE,
            context=EvidenceTransitionContext(
                actor_id=self.moderator.id,
                actor_role="moderator",
            ),
            record_event=self.repository.record_attachment_event,
        )
        self.db.rollback()

        reloaded = self.db.get(IssueRequestAttachment, attachment_id)
        assert reloaded is not None
        events = self.repository.list_attachment_events(attachment_id=attachment_id)
        self.assertEqual(reloaded.status, IssueRequestAttachmentStatus.PENDING_REVIEW)
        self.assertEqual(
            [event.event_type for event in events],
            [IssueRequestAttachmentEventType.EVIDENCE_UPLOADED],
        )

    def test_event_history_orders_by_created_at_then_event_id(self) -> None:
        attachment = IssueRequestAttachment(
            issue_request_id=self.issue_request.id,
            uploader_user_id=self.user.id,
            attachment_type=IssueRequestAttachmentType.IMAGE,
            file_name="ordered.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            storage_key=f"issue-requests/{self.issue_request.id}/ordered.jpg",
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        )
        self.db.add(attachment)
        self.db.flush()
        same_time = datetime(2026, 9, 18, 15, 0, tzinfo=UTC)
        self.db.add_all(
            [
                IssueRequestAttachmentEvent(
                    event_id="event_b",
                    event_type=IssueRequestAttachmentEventType.EVIDENCE_HIDDEN,
                    request_id=self.issue_request.id,
                    evidence_id=attachment.id,
                    actor_id=self.moderator.id,
                    to_status=IssueRequestAttachmentStatus.HIDDEN,
                    to_visibility=IssueRequestAttachmentVisibility.HIDDEN,
                    created_at=same_time,
                ),
                IssueRequestAttachmentEvent(
                    event_id="event_a",
                    event_type=IssueRequestAttachmentEventType.EVIDENCE_RESTORED,
                    request_id=self.issue_request.id,
                    evidence_id=attachment.id,
                    actor_id=self.moderator.id,
                    to_status=IssueRequestAttachmentStatus.APPROVED,
                    to_visibility=IssueRequestAttachmentVisibility.PUBLIC,
                    created_at=same_time,
                ),
            ]
        )
        self.db.flush()

        events = self.repository.list_attachment_events(attachment_id=attachment.id)

        self.assertEqual([event.event_id for event in events], ["event_a", "event_b"])

    def test_request_tombstone_preserves_attachment_and_event_identity(self) -> None:
        attachment = self.repository.create_attachment(
            issue_request_id=self.issue_request.id,
            uploader_user_id=self.user.id,
            attachment_type=IssueRequestAttachmentType.IMAGE,
            file_name="delete-request.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            storage_key=f"issue-requests/{self.issue_request.id}/delete-request.jpg",
        )
        request_id = self.issue_request.id
        evidence_id = attachment.id

        self.repository.tombstone_request(
            issue_request=self.issue_request,
            actor_user_id=self.user.id,
            actor_role="normal_user",
            reason=IssueRequestTombstoneReason.REQUESTER_DELETED,
            tombstoned_at=datetime.now(UTC),
        )

        retained_attachment = self.db.get(IssueRequestAttachment, evidence_id)
        events = list(
            self.db.scalars(
                select(IssueRequestAttachmentEvent)
                .where(IssueRequestAttachmentEvent.evidence_id == evidence_id)
                .order_by(IssueRequestAttachmentEvent.created_at)
            )
        )
        self.assertIsNotNone(retained_attachment)
        assert retained_attachment is not None
        self.assertEqual(retained_attachment.issue_request_id, request_id)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_type, IssueRequestAttachmentEventType.EVIDENCE_UPLOADED)
        self.assertEqual(events[0].request_id, request_id)
        self.assertEqual(events[0].evidence_id, evidence_id)
        self.assertEqual(events[0].actor_id, self.user.id)


if __name__ == "__main__":
    unittest.main()
