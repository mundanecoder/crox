from datetime import UTC, datetime, timedelta

from sqlalchemy import JSON, and_, case, delete, desc, func, literal, or_, select, union_all
from sqlalchemy.orm import Session

from crox.issue_requests.models import IssueRequest
from crox.issue_requests.models import (
    IssueRequestAttachment,
    IssueRequestAttachmentStatus,
    IssueRequestAttachmentType,
    IssueRequestAttachmentVisibility,
    IssueRequestStatus,
)
from crox.issues.models import (
    Issue,
    IssueChallenge,
    IssueChallengeStatus,
    IssueComment,
    IssueCommentReport,
    IssueCommentSupport,
    IssueCommentStatus,
    IssueContentReportStatus,
    IssueEvidenceSupport,
    IssueHelpApplication,
    IssueHelpApplicationStatus,
    IssueHelpAssignment,
    IssueHelpAssignmentStatus,
    IssueReport,
    IssueRoomAffectedMarker,
    IssueRoomWatch,
    IssueSignal,
    IssueSignalType,
    IssueStatus,
    IssueVideoUpdate,
    IssueVideoUpdateReport,
    IssueVideoUpdateReportReason,
    IssueVideoUpdateStatus,
)
from crox.users.models import ProfileVisibility, User

IssueActivityItem = dict[str, object]
IssueContentReportItem = dict[str, object]


def _public_user_display_name(user: User) -> str:
    if user.profile_visibility != ProfileVisibility.PUBLIC:
        return "Crox user"
    public_handle = user.username or f"user-{user.id[:8]}"
    if user.show_display_name_on_profile and user.display_name:
        return user.display_name
    return public_handle


class IssueRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    @property
    def db(self) -> Session:
        return self._db

    def list_published(self) -> list[Issue]:
        urgency_rank = case(
            (Issue.urgency_level == "emergency", 0),
            (Issue.urgency_level == "high", 1),
            (Issue.urgency_level == "medium", 2),
            (Issue.urgency_level == "low", 3),
            else_=4,
        )
        return list(
            self._db.scalars(
                select(Issue)
                .where(self._public_issue_filter())
                .order_by(urgency_rank, desc(Issue.created_at))
            )
        )

    def list_moderation_page(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        status_filter: IssueStatus | None = None,
        creator_user_id: str | None = None,
        review_scope_filters: list[dict[str, object]] | None = None,
    ) -> tuple[list[Issue], int]:
        filters = []
        if status_filter is not None:
            filters.append(Issue.status == status_filter)
        if creator_user_id is not None:
            filters.append(Issue.creator_user_id == creator_user_id)
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Issue.title.ilike(pattern),
                    Issue.description.ilike(pattern),
                    Issue.topic.ilike(pattern),
                    Issue.scope.ilike(pattern),
                    Issue.location.ilike(pattern),
                )
            )
        if review_scope_filters is not None:
            scope_conditions = []
            for review_scope_filter in review_scope_filters:
                state = _normalize_scope_text(review_scope_filter.get("state"))
                if not state:
                    continue

                conditions = [func.lower(Issue.state) == state]
                district = _normalize_scope_text(review_scope_filter.get("district"))
                if district:
                    conditions.append(func.lower(Issue.district) == district)

                topics = {
                    _normalize_scope_text(topic)
                    for topic in review_scope_filter.get("topics") or []
                    if _normalize_scope_text(topic)
                }
                if topics:
                    conditions.append(func.lower(Issue.topic).in_(topics))

                scope_conditions.append(and_(*conditions))

            if not scope_conditions:
                return [], 0
            filters.append(or_(*scope_conditions))

        total = (
            self._db.scalar(select(func.count()).select_from(Issue).where(*filters))
            or 0
        )
        items = list(
            self._db.scalars(
                select(Issue)
                .where(*filters)
                .order_by(desc(Issue.updated_at), desc(Issue.created_at))
                .limit(limit)
                .offset(offset)
            )
        )
        return items, total

    def get_by_slug(self, slug: str) -> Issue | None:
        return self._db.scalar(
            select(Issue).where(Issue.slug == slug, self._public_issue_filter())
        )

    def get_any_by_slug(self, slug: str) -> Issue | None:
        return self._db.scalar(select(Issue).where(Issue.slug == slug))

    def save_issue(self, issue: Issue) -> Issue:
        self._db.add(issue)
        self._db.flush()
        self._db.refresh(issue)
        return issue

    def get_creator(self, issue: Issue) -> User | None:
        return self._db.get(User, issue.creator_user_id)

    def list_approved_evidence(self, issue: Issue) -> list[IssueRequestAttachment]:
        if issue.source_issue_request_id is None:
            return []

        return list(
            self._db.scalars(
                select(IssueRequestAttachment)
                .where(
                    IssueRequestAttachment.issue_request_id
                    == issue.source_issue_request_id,
                    *_public_evidence_filters(),
                )
                .order_by(desc(IssueRequestAttachment.created_at))
            )
        )

    def get_current_public_primary_image(
        self, issue: Issue
    ) -> IssueRequestAttachment | None:
        if (
            issue.source_issue_request_id is None
            or issue.primary_image_storage_key is None
        ):
            return None

        return self._db.scalar(
            select(IssueRequestAttachment).where(
                IssueRequestAttachment.issue_request_id == issue.source_issue_request_id,
                IssueRequestAttachment.attachment_type == IssueRequestAttachmentType.IMAGE,
                IssueRequestAttachment.storage_key == issue.primary_image_storage_key,
                *_public_evidence_filters(),
            )
        )

    def count_visible_comments(self, issue: Issue) -> int:
        return (
            self._db.scalar(
                select(func.count())
                .select_from(IssueComment)
                .where(
                    IssueComment.issue_id == issue.id,
                    IssueComment.status == IssueCommentStatus.VISIBLE,
                )
            )
            or 0
        )

    def list_visible_comments(self, issue: Issue) -> list[tuple[IssueComment, User]]:
        return list(
            self._db.execute(
                select(IssueComment, User)
                .join(User, User.id == IssueComment.author_user_id)
                .where(
                    IssueComment.issue_id == issue.id,
                    IssueComment.status.in_(
                        [IssueCommentStatus.VISIBLE, IssueCommentStatus.DELETED]
                    ),
                )
                .order_by(IssueComment.created_at)
            ).all()
        )

    def list_public_activity(
        self,
        *,
        issue: Issue,
        limit: int = 20,
    ) -> list[IssueActivityItem]:
        items: list[IssueActivityItem] = [
            {
                "event_type": "room_opened",
                "label": "Room opened",
                "subject": issue.title,
                "actor_display_name": None,
                "occurred_at": issue.created_at,
            }
        ]

        if issue.source_issue_request_id is not None:
            for attachment, uploader in self._db.execute(
                select(IssueRequestAttachment, User)
                .join(User, User.id == IssueRequestAttachment.uploader_user_id)
                .where(
                    IssueRequestAttachment.issue_request_id
                    == issue.source_issue_request_id,
                    *_public_evidence_filters(),
                )
            ).all():
                items.append(
                    {
                        "event_type": "evidence_approved",
                        "label": "Evidence verified",
                        "subject": attachment.file_name,
                        "actor_display_name": _public_user_display_name(uploader),
                        "occurred_at": attachment.reviewed_at or attachment.created_at,
                    }
                )

        for comment, author in self.list_visible_comments(issue):
            items.append(
                {
                    "event_type": "comment_approved",
                    "label": "Comment approved",
                    "subject": comment.body[:120],
                    "actor_display_name": _public_user_display_name(author),
                    "occurred_at": comment.reviewed_at or comment.created_at,
                }
            )

        for challenge, challenger in self.list_accepted_challenges(issue):
            items.append(
                {
                    "event_type": "challenge_accepted",
                    "label": "Challenge verified",
                    "subject": challenge.reason,
                    "actor_display_name": _public_user_display_name(challenger),
                    "occurred_at": challenge.reviewed_at or challenge.created_at,
                }
            )

        for watch, user in self._db.execute(
            select(IssueRoomWatch, User)
            .join(User, User.id == IssueRoomWatch.user_id)
            .where(IssueRoomWatch.issue_id == issue.id)
        ).all():
            items.append(
                {
                    "event_type": "watch_added",
                    "label": "Room watched",
                    "subject": None,
                    "actor_display_name": _public_user_display_name(user),
                    "occurred_at": watch.created_at,
                }
            )

        for marker, user in self._db.execute(
            select(IssueRoomAffectedMarker, User)
            .join(User, User.id == IssueRoomAffectedMarker.user_id)
            .where(IssueRoomAffectedMarker.issue_id == issue.id)
        ).all():
            items.append(
                {
                    "event_type": "affected_marked",
                    "label": "Affected person joined",
                    "subject": None,
                    "actor_display_name": _public_user_display_name(user),
                    "occurred_at": marker.created_at,
                }
            )

        return sorted(
            items,
            key=lambda item: item["occurred_at"],
            reverse=True,
        )[:limit]

    def count_accepted_challenges(self, issue: Issue) -> int:
        return (
            self._db.scalar(
                select(func.count())
                .select_from(IssueChallenge)
                .where(
                    IssueChallenge.issue_id == issue.id,
                    IssueChallenge.status == IssueChallengeStatus.ACCEPTED,
                )
            )
            or 0
        )

    def list_active_help_assignments(self, issue: Issue) -> list[tuple[IssueHelpAssignment, User]]:
        return list(
            self._db.execute(
                select(IssueHelpAssignment, User)
                .join(User, User.id == IssueHelpAssignment.helper_user_id)
                .where(
                    IssueHelpAssignment.issue_id == issue.id,
                    IssueHelpAssignment.status == IssueHelpAssignmentStatus.ACTIVE,
                )
                .order_by(IssueHelpAssignment.help_type, IssueHelpAssignment.created_at)
            ).all()
        )

    def list_help_application_review_queue_page(
        self,
        *,
        limit: int,
        offset: int,
    ) -> tuple[list[tuple[IssueHelpApplication, Issue, User]], int]:
        base_filter = IssueHelpApplication.status == IssueHelpApplicationStatus.PENDING_REVIEW
        total = (
            self._db.scalar(
                select(func.count()).select_from(IssueHelpApplication).where(base_filter)
            )
            or 0
        )
        rows = list(
            self._db.execute(
                select(IssueHelpApplication, Issue, User)
                .join(Issue, Issue.id == IssueHelpApplication.issue_id)
                .join(User, User.id == IssueHelpApplication.applicant_user_id)
                .where(base_filter)
                .order_by(desc(IssueHelpApplication.created_at))
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return rows, total

    def get_help_application_with_issue(
        self,
        application_id: str,
    ) -> tuple[IssueHelpApplication, Issue, User] | None:
        return self._db.execute(
            select(IssueHelpApplication, Issue, User)
            .join(Issue, Issue.id == IssueHelpApplication.issue_id)
            .join(User, User.id == IssueHelpApplication.applicant_user_id)
            .where(IssueHelpApplication.id == application_id)
        ).first()

    def get_existing_help_application(
        self,
        *,
        issue: Issue,
        applicant_user_id: str,
        help_type: str,
    ) -> IssueHelpApplication | None:
        return self._db.scalar(
            select(IssueHelpApplication).where(
                IssueHelpApplication.issue_id == issue.id,
                IssueHelpApplication.applicant_user_id == applicant_user_id,
                IssueHelpApplication.help_type == help_type,
                IssueHelpApplication.status.in_(
                    [
                        IssueHelpApplicationStatus.PENDING_REVIEW,
                        IssueHelpApplicationStatus.APPROVED,
                    ]
                ),
            )
        )

    def create_help_application(
        self,
        *,
        issue: Issue,
        applicant_user_id: str,
        help_type: str,
        note: str,
        credential_note: str,
    ) -> IssueHelpApplication:
        application = IssueHelpApplication(
            issue_id=issue.id,
            applicant_user_id=applicant_user_id,
            help_type=help_type,
            note=note,
            credential_note=credential_note,
            status=IssueHelpApplicationStatus.PENDING_REVIEW,
        )
        self._db.add(application)
        self._db.flush()
        self._db.refresh(application)
        return application

    def save_help_application(
        self,
        application: IssueHelpApplication,
    ) -> IssueHelpApplication:
        self._db.add(application)
        self._db.flush()
        self._db.refresh(application)
        return application

    def create_or_restore_help_assignment(
        self,
        *,
        issue: Issue,
        helper_user_id: str,
        help_type: str,
        assigned_by_user_id: str | None,
        source_application_id: str | None = None,
    ) -> IssueHelpAssignment:
        assignment = self._db.scalar(
            select(IssueHelpAssignment).where(
                IssueHelpAssignment.issue_id == issue.id,
                IssueHelpAssignment.helper_user_id == helper_user_id,
                IssueHelpAssignment.help_type == help_type,
            )
        )
        if assignment is None:
            assignment = IssueHelpAssignment(
                issue_id=issue.id,
                helper_user_id=helper_user_id,
                help_type=help_type,
                assigned_by_user_id=assigned_by_user_id,
                source_application_id=source_application_id,
                status=IssueHelpAssignmentStatus.ACTIVE,
            )
            self._db.add(assignment)
        else:
            assignment.status = IssueHelpAssignmentStatus.ACTIVE
            assignment.assigned_by_user_id = assigned_by_user_id
            assignment.source_application_id = source_application_id or assignment.source_application_id
        self._db.flush()
        self._db.refresh(assignment)
        return assignment

    def get_user_by_id(self, user_id: str) -> User | None:
        return self._db.get(User, user_id)

    def list_accepted_challenges(self, issue: Issue) -> list[tuple[IssueChallenge, User]]:
        return list(
            self._db.execute(
                select(IssueChallenge, User)
                .join(User, User.id == IssueChallenge.challenger_user_id)
                .where(
                    IssueChallenge.issue_id == issue.id,
                    IssueChallenge.status == IssueChallengeStatus.ACCEPTED,
                )
                .order_by(desc(IssueChallenge.reviewed_at), desc(IssueChallenge.created_at))
            ).all()
        )

    def list_challenge_review_queue_page(
        self,
        *,
        limit: int,
        offset: int,
    ) -> tuple[list[tuple[IssueChallenge, Issue, User]], int]:
        base_filter = IssueChallenge.status == IssueChallengeStatus.PENDING_REVIEW
        total = (
            self._db.scalar(
                select(func.count()).select_from(IssueChallenge).where(base_filter)
            )
            or 0
        )
        rows = list(
            self._db.execute(
                select(IssueChallenge, Issue, User)
                .join(Issue, Issue.id == IssueChallenge.issue_id)
                .join(User, User.id == IssueChallenge.challenger_user_id)
                .where(base_filter)
                .order_by(desc(IssueChallenge.created_at))
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return rows, total

    def get_challenge_with_issue(
        self,
        challenge_id: str,
    ) -> tuple[IssueChallenge, Issue, User] | None:
        return self._db.execute(
            select(IssueChallenge, Issue, User)
            .join(Issue, Issue.id == IssueChallenge.issue_id)
            .join(User, User.id == IssueChallenge.challenger_user_id)
            .where(IssueChallenge.id == challenge_id)
        ).first()

    def create_challenge(
        self,
        *,
        issue: Issue,
        challenger_user_id: str,
        reason: str,
        details: str,
        evidence_note: str,
    ) -> IssueChallenge:
        challenge = IssueChallenge(
            issue_id=issue.id,
            challenger_user_id=challenger_user_id,
            reason=reason,
            details=details,
            evidence_note=evidence_note,
            status=IssueChallengeStatus.PENDING_REVIEW,
        )
        self._db.add(challenge)
        self._db.flush()
        self._db.refresh(challenge)
        return challenge

    def save_challenge(self, challenge: IssueChallenge) -> IssueChallenge:
        self._db.add(challenge)
        self._db.flush()
        self._db.refresh(challenge)
        return challenge

    def get_visible_comment_with_issue(
        self,
        comment_id: str,
    ) -> tuple[IssueComment, Issue, User] | None:
        return self._db.execute(
            select(IssueComment, Issue, User)
            .join(Issue, Issue.id == IssueComment.issue_id)
            .join(User, User.id == IssueComment.author_user_id)
            .where(
                IssueComment.id == comment_id,
                IssueComment.status == IssueCommentStatus.VISIBLE,
                Issue.status == IssueStatus.OPEN,
            )
        ).first()

    def add_comment_support(self, *, comment: IssueComment, user_id: str) -> IssueComment:
        support_exists = (
            self._db.scalar(
                select(IssueCommentSupport.id).where(
                    IssueCommentSupport.comment_id == comment.id,
                    IssueCommentSupport.user_id == user_id,
                )
            )
            is not None
        )
        if support_exists:
            return comment

        self._db.add(IssueCommentSupport(comment_id=comment.id, user_id=user_id))
        comment.support_count += 1
        self._db.flush()
        self._db.refresh(comment)
        return comment

    def remove_comment_support(self, *, comment: IssueComment, user_id: str) -> IssueComment:
        deleted = self._db.execute(
            delete(IssueCommentSupport).where(
                IssueCommentSupport.comment_id == comment.id,
                IssueCommentSupport.user_id == user_id,
            )
        ).rowcount
        if deleted:
            comment.support_count = max(comment.support_count - deleted, 0)
            self._db.flush()
            self._db.refresh(comment)
        return comment

    def get_public_evidence_with_issue(
        self,
        attachment_id: str,
    ) -> tuple[IssueRequestAttachment, Issue] | None:
        return self._db.execute(
            select(IssueRequestAttachment, Issue)
            .join(Issue, Issue.source_issue_request_id == IssueRequestAttachment.issue_request_id)
            .join(IssueRequest, IssueRequest.id == Issue.source_issue_request_id)
            .where(
                IssueRequestAttachment.id == attachment_id,
                *_public_evidence_filters(),
                Issue.status == IssueStatus.OPEN,
                IssueRequest.status == IssueRequestStatus.APPROVED,
            )
        ).first()

    def _public_issue_filter(self):
        approved_source_exists = (
            select(IssueRequest.id)
            .where(
                IssueRequest.id == Issue.source_issue_request_id,
                IssueRequest.status == IssueRequestStatus.APPROVED,
            )
            .exists()
        )
        return and_(
            Issue.status == IssueStatus.OPEN,
            or_(Issue.source_issue_request_id.is_(None), approved_source_exists),
        )

    def add_evidence_support(
        self,
        *,
        attachment: IssueRequestAttachment,
        user_id: str,
    ) -> IssueRequestAttachment:
        support_exists = (
            self._db.scalar(
                select(IssueEvidenceSupport.id).where(
                    IssueEvidenceSupport.attachment_id == attachment.id,
                    IssueEvidenceSupport.user_id == user_id,
                )
            )
            is not None
        )
        if support_exists:
            return attachment

        self._db.add(IssueEvidenceSupport(attachment_id=attachment.id, user_id=user_id))
        attachment.support_count += 1
        self._db.flush()
        self._db.refresh(attachment)
        return attachment

    def remove_evidence_support(
        self,
        *,
        attachment: IssueRequestAttachment,
        user_id: str,
    ) -> IssueRequestAttachment:
        deleted = self._db.execute(
            delete(IssueEvidenceSupport).where(
                IssueEvidenceSupport.attachment_id == attachment.id,
                IssueEvidenceSupport.user_id == user_id,
            )
        ).rowcount
        if deleted:
            attachment.support_count = max(attachment.support_count - deleted, 0)
            self._db.flush()
            self._db.refresh(attachment)
        return attachment

    def list_comment_review_queue_page(
        self,
        *,
        limit: int,
        offset: int,
    ) -> tuple[list[tuple[IssueComment, Issue, User]], int]:
        base_filter = IssueComment.status == IssueCommentStatus.PENDING_REVIEW
        total = (
            self._db.scalar(
                select(func.count()).select_from(IssueComment).where(base_filter)
            )
            or 0
        )
        rows = list(
            self._db.execute(
                select(IssueComment, Issue, User)
                .join(Issue, Issue.id == IssueComment.issue_id)
                .join(User, User.id == IssueComment.author_user_id)
                .where(base_filter)
                .order_by(desc(IssueComment.created_at))
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return rows, total

    def get_comment_with_issue(self, comment_id: str) -> tuple[IssueComment, Issue, User] | None:
        return self._db.execute(
            select(IssueComment, Issue, User)
            .join(Issue, Issue.id == IssueComment.issue_id)
            .join(User, User.id == IssueComment.author_user_id)
            .where(IssueComment.id == comment_id)
        ).first()

    def lock_user(self, user_id: str) -> None:
        self._db.scalar(select(User.id).where(User.id == user_id).with_for_update())

    def get_comment_by_idempotency_key(
        self, *, author_user_id: str, idempotency_key: str
    ) -> IssueComment | None:
        return self._db.scalar(
            select(IssueComment).where(
                IssueComment.author_user_id == author_user_id,
                IssueComment.idempotency_key == idempotency_key,
            )
        )

    def get_issue_by_id(self, issue_id: str) -> Issue | None:
        return self._db.get(Issue, issue_id)

    def create_comment(
        self,
        *,
        issue: Issue,
        author_user_id: str,
        body: str,
        parent_comment_id: str | None,
        idempotency_key: str,
        request_fingerprint: str,
        comment_status: IssueCommentStatus = IssueCommentStatus.VISIBLE,
    ) -> IssueComment:
        comment = IssueComment(
            issue_id=issue.id,
            author_user_id=author_user_id,
            parent_comment_id=parent_comment_id,
            body=body,
            idempotency_key=idempotency_key,
            request_fingerprint=request_fingerprint,
            status=comment_status,
        )
        self._db.add(comment)
        self._db.flush()
        self._db.refresh(comment)
        return comment

    def save_comment(self, comment: IssueComment) -> IssueComment:
        self._db.add(comment)
        self._db.flush()
        self._db.refresh(comment)
        return comment

    def has_watch(self, *, issue_id: str, user_id: str) -> bool:
        return (
            self._db.scalar(
                select(IssueRoomWatch.id).where(
                    IssueRoomWatch.issue_id == issue_id,
                    IssueRoomWatch.user_id == user_id,
                )
            )
            is not None
        )

    def has_affected_marker(self, *, issue_id: str, user_id: str) -> bool:
        return (
            self._db.scalar(
                select(IssueRoomAffectedMarker.id).where(
                    IssueRoomAffectedMarker.issue_id == issue_id,
                    IssueRoomAffectedMarker.user_id == user_id,
                )
            )
            is not None
        )

    def get_signal_for_user(self, *, issue: Issue, user_id: str) -> IssueSignal | None:
        return self._db.scalar(
            select(IssueSignal).where(
                IssueSignal.issue_id == issue.id,
                IssueSignal.user_id == user_id,
            )
        )

    def upsert_signal(
        self,
        *,
        issue: Issue,
        user_id: str,
        signal_type: IssueSignalType,
        message: str | None,
    ) -> IssueSignal:
        signal = self.get_signal_for_user(issue=issue, user_id=user_id)
        if signal is None:
            signal = IssueSignal(
                issue_id=issue.id,
                user_id=user_id,
                signal_type=signal_type,
                message=message,
            )
        else:
            signal.signal_type = signal_type
            signal.message = message

        self._db.add(signal)
        self._db.flush()
        self._db.refresh(signal)
        return signal

    def list_signals(self, issue: Issue) -> list[tuple[IssueSignal, User]]:
        return list(
            self._db.execute(
                select(IssueSignal, User)
                .join(User, User.id == IssueSignal.user_id)
                .where(IssueSignal.issue_id == issue.id)
                .order_by(desc(IssueSignal.updated_at), desc(IssueSignal.created_at))
            ).all()
        )

    def count_signals_by_type(self, issue: Issue) -> dict[IssueSignalType, int]:
        counts = {signal_type: 0 for signal_type in IssueSignalType}
        rows = self._db.execute(
            select(IssueSignal.signal_type, func.count())
            .where(IssueSignal.issue_id == issue.id)
            .group_by(IssueSignal.signal_type)
        )
        for signal_type, count in rows:
            counts[IssueSignalType(signal_type)] = count
        return counts

    def create_video_update(
        self,
        *,
        issue: Issue,
        creator_user_id: str,
        title: str,
        caption: str,
        video_storage_key: str,
        video_file_name: str,
        video_content_type: str,
        video_size_bytes: int,
        video_width: int,
        video_height: int,
        duration_seconds: int | None,
    ) -> IssueVideoUpdate:
        video_update = IssueVideoUpdate(
            issue_id=issue.id,
            creator_user_id=creator_user_id,
            title=title,
            caption=caption,
            video_storage_key=video_storage_key,
            raw_object_key=video_storage_key,
            video_file_name=video_file_name,
            video_content_type=video_content_type,
            video_size_bytes=video_size_bytes,
            source_size_bytes=video_size_bytes,
            video_width=video_width,
            video_height=video_height,
            duration_seconds=duration_seconds,
            status=IssueVideoUpdateStatus.PROCESSING,
        )
        self._db.add(video_update)
        self._db.flush()
        self._db.refresh(video_update)
        return video_update

    def create_video_update_upload_session(
        self,
        *,
        issue: Issue,
        creator_user_id: str,
        raw_object_key: str,
        video_file_name: str,
        video_content_type: str,
        source_size_bytes: int,
    ) -> IssueVideoUpdate:
        video_update = IssueVideoUpdate(
            issue_id=issue.id,
            creator_user_id=creator_user_id,
            title="",
            caption="",
            video_storage_key=raw_object_key,
            raw_object_key=raw_object_key,
            video_file_name=video_file_name,
            video_content_type=video_content_type,
            video_size_bytes=source_size_bytes,
            source_size_bytes=source_size_bytes,
            video_width=1,
            video_height=1,
            status=IssueVideoUpdateStatus.UPLOADING,
        )
        self._db.add(video_update)
        self._db.flush()
        self._db.refresh(video_update)
        return video_update

    def list_approved_video_updates_page(
        self,
        *,
        limit: int,
        offset: int,
    ) -> tuple[list[tuple[IssueVideoUpdate, Issue, User]], int]:
        filters = [IssueVideoUpdate.status.in_(self._public_video_update_statuses())]
        total = (
            self._db.scalar(
                select(func.count())
                .select_from(IssueVideoUpdate)
                .join(Issue, Issue.id == IssueVideoUpdate.issue_id)
                .where(*filters, self._public_issue_filter())
            )
            or 0
        )
        rows = list(
            self._db.execute(
                select(IssueVideoUpdate, Issue, User)
                .join(Issue, Issue.id == IssueVideoUpdate.issue_id)
                .join(User, User.id == IssueVideoUpdate.creator_user_id)
                .where(*filters, self._public_issue_filter())
                .order_by(desc(IssueVideoUpdate.created_at))
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return rows, total

    def list_approved_video_updates_for_issue(
        self,
        issue: Issue,
    ) -> list[tuple[IssueVideoUpdate, User]]:
        return list(
            self._db.execute(
                select(IssueVideoUpdate, User)
                .join(User, User.id == IssueVideoUpdate.creator_user_id)
                .where(
                    IssueVideoUpdate.issue_id == issue.id,
                    IssueVideoUpdate.status.in_(self._public_video_update_statuses()),
                )
                .order_by(desc(IssueVideoUpdate.created_at))
            ).all()
        )

    def _public_video_update_statuses(self) -> tuple[IssueVideoUpdateStatus, ...]:
        return (
            IssueVideoUpdateStatus.APPROVED,
            IssueVideoUpdateStatus.PUBLISHED,
        )

    def get_video_update_with_issue(
        self,
        video_update_id: str,
    ) -> tuple[IssueVideoUpdate, Issue, User] | None:
        return self._db.execute(
            select(IssueVideoUpdate, Issue, User)
            .join(Issue, Issue.id == IssueVideoUpdate.issue_id)
            .join(User, User.id == IssueVideoUpdate.creator_user_id)
            .where(IssueVideoUpdate.id == video_update_id)
        ).one_or_none()

    def list_video_update_moderation_page(
        self,
        *,
        limit: int,
        offset: int,
        status_filter: IssueVideoUpdateStatus | None,
    ) -> tuple[list[tuple[IssueVideoUpdate, Issue, User]], int]:
        filters = []
        if status_filter is not None:
            filters.append(IssueVideoUpdate.status == status_filter)

        total = (
            self._db.scalar(
                select(func.count()).select_from(IssueVideoUpdate).where(*filters)
            )
            or 0
        )
        rows = list(
            self._db.execute(
                select(IssueVideoUpdate, Issue, User)
                .join(Issue, Issue.id == IssueVideoUpdate.issue_id)
                .join(User, User.id == IssueVideoUpdate.creator_user_id)
                .where(*filters)
                .order_by(desc(IssueVideoUpdate.created_at))
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return rows, total

    def list_video_updates_for_creator_page(
        self,
        *,
        creator_user_id: str,
        limit: int,
        offset: int,
    ) -> tuple[list[tuple[IssueVideoUpdate, Issue, User]], int]:
        filters = [IssueVideoUpdate.creator_user_id == creator_user_id]
        total = (
            self._db.scalar(
                select(func.count()).select_from(IssueVideoUpdate).where(*filters)
            )
            or 0
        )
        rows = list(
            self._db.execute(
                select(IssueVideoUpdate, Issue, User)
                .join(Issue, Issue.id == IssueVideoUpdate.issue_id)
                .join(User, User.id == IssueVideoUpdate.creator_user_id)
                .where(*filters)
                .order_by(desc(IssueVideoUpdate.created_at))
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return rows, total

    def list_processing_video_update_ids(self, *, limit: int) -> list[str]:
        return list(
            self._db.scalars(
                select(IssueVideoUpdate.id)
                .where(IssueVideoUpdate.status == IssueVideoUpdateStatus.PROCESSING)
                .order_by(IssueVideoUpdate.created_at)
                .limit(limit)
            ).all()
        )

    def list_content_report_moderation_page(
        self,
        *,
        limit: int,
        offset: int,
        status_filter: IssueContentReportStatus | None,
        target_type: str | None,
        report_id: str | None = None,
    ) -> tuple[list[IssueContentReportItem], int]:
        queries = []
        if target_type in {None, "issue"}:
            queries.append(
                select(
                    IssueReport.id.label("id"),
                    literal("issue").label("target_type"),
                    IssueReport.issue_id.label("target_id"),
                    Issue.id.label("issue_id"),
                    Issue.slug.label("issue_slug"),
                    Issue.title.label("issue_title"),
                    Issue.title.label("target_title"),
                    Issue.description.label("target_excerpt"),
                    Issue.status.label("target_status"),
                    IssueReport.reporter_user_id.label("reporter_user_id"),
                    User.display_name.label("reporter_display_name"),
                    User.username.label("reporter_username"),
                    User.email.label("reporter_email"),
                    IssueReport.reason.label("reason"),
                    IssueReport.message.label("message"),
                    IssueReport.status.label("status"),
                    IssueReport.created_at.label("created_at"),
                    IssueReport.updated_at.label("updated_at"),
                    IssueReport.reviewed_by_user_id.label("reviewed_by_user_id"),
                    IssueReport.review_reason.label("review_reason"),
                    IssueReport.reviewed_at.label("reviewed_at"),
                    literal([], type_=JSON).label("safety_frame_object_keys"),
                )
                .join(Issue, Issue.id == IssueReport.issue_id)
                .join(User, User.id == IssueReport.reporter_user_id)
                .where(
                    *(
                        [IssueReport.status == status_filter]
                        if status_filter is not None
                        else []
                    ),
                    *([IssueReport.id == report_id] if report_id is not None else []),
                )
            )
        if target_type in {None, "comment"}:
            queries.append(
                select(
                    IssueCommentReport.id.label("id"),
                    literal("comment").label("target_type"),
                    IssueCommentReport.comment_id.label("target_id"),
                    Issue.id.label("issue_id"),
                    Issue.slug.label("issue_slug"),
                    Issue.title.label("issue_title"),
                    literal("Comment").label("target_title"),
                    IssueComment.body.label("target_excerpt"),
                    IssueComment.status.label("target_status"),
                    IssueCommentReport.reporter_user_id.label("reporter_user_id"),
                    User.display_name.label("reporter_display_name"),
                    User.username.label("reporter_username"),
                    User.email.label("reporter_email"),
                    IssueCommentReport.reason.label("reason"),
                    IssueCommentReport.message.label("message"),
                    IssueCommentReport.status.label("status"),
                    IssueCommentReport.created_at.label("created_at"),
                    IssueCommentReport.updated_at.label("updated_at"),
                    IssueCommentReport.reviewed_by_user_id.label("reviewed_by_user_id"),
                    IssueCommentReport.review_reason.label("review_reason"),
                    IssueCommentReport.reviewed_at.label("reviewed_at"),
                    literal([], type_=JSON).label("safety_frame_object_keys"),
                )
                .join(IssueComment, IssueComment.id == IssueCommentReport.comment_id)
                .join(Issue, Issue.id == IssueComment.issue_id)
                .join(User, User.id == IssueCommentReport.reporter_user_id)
                .where(
                    *(
                        [IssueCommentReport.status == status_filter]
                        if status_filter is not None
                        else []
                    ),
                    *(
                        [IssueCommentReport.id == report_id]
                        if report_id is not None
                        else []
                    ),
                )
            )
        if target_type in {None, "video_update"}:
            queries.append(
                select(
                    IssueVideoUpdateReport.id.label("id"),
                    literal("video_update").label("target_type"),
                    IssueVideoUpdateReport.video_update_id.label("target_id"),
                    Issue.id.label("issue_id"),
                    Issue.slug.label("issue_slug"),
                    Issue.title.label("issue_title"),
                    IssueVideoUpdate.title.label("target_title"),
                    IssueVideoUpdate.caption.label("target_excerpt"),
                    IssueVideoUpdate.status.label("target_status"),
                    IssueVideoUpdateReport.reporter_user_id.label("reporter_user_id"),
                    User.display_name.label("reporter_display_name"),
                    User.username.label("reporter_username"),
                    User.email.label("reporter_email"),
                    IssueVideoUpdateReport.reason.label("reason"),
                    IssueVideoUpdateReport.message.label("message"),
                    IssueVideoUpdateReport.status.label("status"),
                    IssueVideoUpdateReport.created_at.label("created_at"),
                    IssueVideoUpdateReport.updated_at.label("updated_at"),
                    IssueVideoUpdateReport.reviewed_by_user_id.label("reviewed_by_user_id"),
                    IssueVideoUpdateReport.review_reason.label("review_reason"),
                    IssueVideoUpdateReport.reviewed_at.label("reviewed_at"),
                    IssueVideoUpdate.safety_frame_object_keys.label(
                        "safety_frame_object_keys"
                    ),
                )
                .join(
                    IssueVideoUpdate,
                    IssueVideoUpdate.id == IssueVideoUpdateReport.video_update_id,
                )
                .join(Issue, Issue.id == IssueVideoUpdate.issue_id)
                .join(User, User.id == IssueVideoUpdateReport.reporter_user_id)
                .where(
                    *(
                        [IssueVideoUpdateReport.status == status_filter]
                        if status_filter is not None
                        else []
                    ),
                    *(
                        [IssueVideoUpdateReport.id == report_id]
                        if report_id is not None
                        else []
                    ),
                )
            )
        if not queries:
            return [], 0

        report_union = union_all(*queries).subquery()
        total = self._db.scalar(select(func.count()).select_from(report_union)) or 0
        rows = self._db.execute(
            select(report_union)
            .order_by(desc(report_union.c.created_at))
            .limit(limit)
            .offset(offset)
        ).all()
        return [dict(row._mapping) for row in rows], total

    def resolve_content_report(
        self,
        *,
        target_type: str,
        report_id: str,
        reviewer_user_id: str,
        status: IssueContentReportStatus,
        review_reason: str,
    ) -> bool:
        model_by_type = {
            "issue": IssueReport,
            "comment": IssueCommentReport,
            "video_update": IssueVideoUpdateReport,
        }
        model = model_by_type.get(target_type)
        if model is None:
            return False

        report = self._db.get(model, report_id)
        if report is None:
            return False

        report.status = status
        report.reviewed_by_user_id = reviewer_user_id
        report.review_reason = review_reason
        report.reviewed_at = datetime.now(UTC)
        self._db.flush()
        return True

    def save_video_update(self, video_update: IssueVideoUpdate) -> IssueVideoUpdate:
        self._db.flush()
        self._db.refresh(video_update)
        return video_update

    def delete_video_update(self, video_update: IssueVideoUpdate) -> None:
        self._db.execute(
            delete(IssueVideoUpdateReport).where(
                IssueVideoUpdateReport.video_update_id == video_update.id
            )
        )
        self._db.delete(video_update)
        self._db.flush()

    def upsert_issue_report(
        self,
        *,
        issue_id: str,
        reporter_user_id: str,
        reason: IssueVideoUpdateReportReason,
        message: str | None,
    ) -> IssueReport:
        report = self._db.scalar(
            select(IssueReport).where(
                IssueReport.issue_id == issue_id,
                IssueReport.reporter_user_id == reporter_user_id,
            )
        )
        if report is None:
            report = IssueReport(
                issue_id=issue_id,
                reporter_user_id=reporter_user_id,
                reason=reason,
                message=message,
            )
            self._db.add(report)
        else:
            report.reason = reason
            report.message = message
            report.status = IssueContentReportStatus.PENDING_REVIEW
            report.reviewed_by_user_id = None
            report.review_reason = None
            report.reviewed_at = None
        self._db.flush()
        self._db.refresh(report)
        return report

    def upsert_comment_report(
        self,
        *,
        comment_id: str,
        reporter_user_id: str,
        reason: IssueVideoUpdateReportReason,
        message: str | None,
    ) -> IssueCommentReport:
        report = self._db.scalar(
            select(IssueCommentReport).where(
                IssueCommentReport.comment_id == comment_id,
                IssueCommentReport.reporter_user_id == reporter_user_id,
            )
        )
        if report is None:
            report = IssueCommentReport(
                comment_id=comment_id,
                reporter_user_id=reporter_user_id,
                reason=reason,
                message=message,
            )
            self._db.add(report)
        else:
            report.reason = reason
            report.message = message
            report.status = IssueContentReportStatus.PENDING_REVIEW
            report.reviewed_by_user_id = None
            report.review_reason = None
            report.reviewed_at = None
        self._db.flush()
        self._db.refresh(report)
        return report

    def upsert_video_update_report(
        self,
        *,
        video_update_id: str,
        reporter_user_id: str,
        reason: IssueVideoUpdateReportReason,
        message: str | None,
    ) -> IssueVideoUpdateReport:
        report = self._db.scalar(
            select(IssueVideoUpdateReport).where(
                IssueVideoUpdateReport.video_update_id == video_update_id,
                IssueVideoUpdateReport.reporter_user_id == reporter_user_id,
            )
        )
        if report is None:
            report = IssueVideoUpdateReport(
                video_update_id=video_update_id,
                reporter_user_id=reporter_user_id,
                reason=reason,
                message=message,
            )
            self._db.add(report)
        else:
            report.reason = reason
            report.message = message
            report.status = IssueContentReportStatus.PENDING_REVIEW
            report.reviewed_by_user_id = None
            report.review_reason = None
            report.reviewed_at = None
        self._db.flush()
        self._db.refresh(report)
        return report

    def count_video_update_reports(self, video_update_id: str) -> int:
        return (
            self._db.scalar(
                select(func.count())
                .select_from(IssueVideoUpdateReport)
                .where(IssueVideoUpdateReport.video_update_id == video_update_id)
            )
            or 0
        )

    def count_pending_video_update_reporters(self, video_update_id: str) -> int:
        return (
            self._db.scalar(
                select(func.count(func.distinct(IssueVideoUpdateReport.reporter_user_id)))
                .select_from(IssueVideoUpdateReport)
                .where(
                    IssueVideoUpdateReport.video_update_id == video_update_id,
                    IssueVideoUpdateReport.status
                    == IssueContentReportStatus.PENDING_REVIEW,
                )
            )
            or 0
        )

    def pause_user_video_uploads(
        self,
        *,
        user: User,
        paused_until: datetime,
        reason: str,
    ) -> User:
        user.video_upload_paused_until = paused_until
        user.video_upload_restriction_reason = reason
        self._db.add(user)
        self._db.flush()
        self._db.refresh(user)
        return user

    def add_watch(self, *, issue: Issue, user_id: str) -> Issue:
        if self.has_watch(issue_id=issue.id, user_id=user_id):
            return issue

        self._db.add(IssueRoomWatch(issue_id=issue.id, user_id=user_id))
        issue.watcher_count += 1
        self._db.flush()
        self._db.refresh(issue)
        return issue

    def remove_watch(self, *, issue: Issue, user_id: str) -> Issue:
        deleted = self._db.execute(
            delete(IssueRoomWatch).where(
                IssueRoomWatch.issue_id == issue.id,
                IssueRoomWatch.user_id == user_id,
            )
        ).rowcount
        if deleted:
            issue.watcher_count = max(issue.watcher_count - deleted, 0)
            self._db.flush()
            self._db.refresh(issue)
        return issue

    def add_affected_marker(self, *, issue: Issue, user_id: str) -> Issue:
        if self.has_affected_marker(issue_id=issue.id, user_id=user_id):
            return issue

        self._db.add(IssueRoomAffectedMarker(issue_id=issue.id, user_id=user_id))
        issue.affected_count += 1
        self._db.flush()
        self._db.refresh(issue)
        return issue

    def remove_affected_marker(self, *, issue: Issue, user_id: str) -> Issue:
        deleted = self._db.execute(
            delete(IssueRoomAffectedMarker).where(
                IssueRoomAffectedMarker.issue_id == issue.id,
                IssueRoomAffectedMarker.user_id == user_id,
            )
        ).rowcount
        if deleted:
            issue.affected_count = max(issue.affected_count - deleted, 0)
            self._db.flush()
            self._db.refresh(issue)
        return issue

    def get_by_source_issue_request_id(self, issue_request_id: str) -> Issue | None:
        return self._db.scalar(
            select(Issue).where(Issue.source_issue_request_id == issue_request_id)
        )

    def slug_exists(self, slug: str) -> bool:
        return self._db.scalar(select(Issue.id).where(Issue.slug == slug)) is not None

    def create_from_issue_request(
        self,
        *,
        issue_request: IssueRequest,
        approved_by_user_id: str,
        slug: str,
    ) -> Issue:
        issue = Issue(
            source_issue_request_id=issue_request.id,
            creator_user_id=issue_request.creator_user_id,
            approved_by_user_id=approved_by_user_id,
            slug=slug,
            title=issue_request.title,
            description=issue_request.description,
            topic=issue_request.topic,
            room_type=issue_request.room_type,
            room_intent=issue_request.room_intent,
            issue_type=issue_request.issue_type,
            short_summary=issue_request.short_summary,
            urgency_level=issue_request.urgency_level,
            why_now=issue_request.why_now,
            public_interest_reason=issue_request.public_interest_reason,
            ownership_mode=issue_request.ownership_mode,
            comments_policy=issue_request.comments_policy,
            evidence_policy=issue_request.evidence_policy,
            clips_policy=issue_request.clips_policy,
            creator_identity_policy=issue_request.creator_identity_policy,
            affected_groups=issue_request.affected_groups or [],
            affected_scope=issue_request.affected_scope,
            impact_started_at=issue_request.impact_started_at,
            is_recurring=issue_request.is_recurring,
            responsible_parties=issue_request.responsible_parties or [],
            prior_complaint_reference=issue_request.prior_complaint_reference,
            official_document_note=issue_request.official_document_note,
            desired_outcomes=issue_request.desired_outcomes or [],
            first_public_action=issue_request.first_public_action,
            supporting_links=issue_request.supporting_links or [],
            scope=issue_request.scope,
            state=issue_request.state,
            district=issue_request.district,
            location=issue_request.location,
            latitude=issue_request.latitude,
            longitude=issue_request.longitude,
            evidence_note=issue_request.evidence_note,
            show_creator_name=issue_request.show_creator_name,
            approved_help_types=issue_request.approved_help_types,
            signal_window_ends_at=datetime.now(UTC) + timedelta(hours=24),
            status=IssueStatus.OPEN,
        )
        self._sync_primary_image(issue=issue, issue_request=issue_request)
        self._db.add(issue)
        self._db.flush()
        self._db.refresh(issue)
        return issue

    def update_from_issue_request(self, *, issue_request: IssueRequest) -> Issue | None:
        issue = self.get_by_source_issue_request_id(issue_request.id)
        if issue is None:
            return None

        issue.title = issue_request.title
        issue.description = issue_request.description
        issue.topic = issue_request.topic
        issue.room_type = issue_request.room_type
        issue.room_intent = issue_request.room_intent
        issue.issue_type = issue_request.issue_type
        issue.short_summary = issue_request.short_summary
        issue.urgency_level = issue_request.urgency_level
        issue.why_now = issue_request.why_now
        issue.public_interest_reason = issue_request.public_interest_reason
        issue.ownership_mode = issue_request.ownership_mode
        issue.comments_policy = issue_request.comments_policy
        issue.evidence_policy = issue_request.evidence_policy
        issue.clips_policy = issue_request.clips_policy
        issue.creator_identity_policy = issue_request.creator_identity_policy
        issue.affected_groups = issue_request.affected_groups or []
        issue.affected_scope = issue_request.affected_scope
        issue.impact_started_at = issue_request.impact_started_at
        issue.is_recurring = issue_request.is_recurring
        issue.responsible_parties = issue_request.responsible_parties or []
        issue.prior_complaint_reference = issue_request.prior_complaint_reference
        issue.official_document_note = issue_request.official_document_note
        issue.desired_outcomes = issue_request.desired_outcomes or []
        issue.first_public_action = issue_request.first_public_action
        issue.supporting_links = issue_request.supporting_links or []
        issue.scope = issue_request.scope
        issue.state = issue_request.state
        issue.district = issue_request.district
        issue.location = issue_request.location
        issue.latitude = issue_request.latitude
        issue.longitude = issue_request.longitude
        issue.evidence_note = issue_request.evidence_note
        issue.show_creator_name = issue_request.show_creator_name
        issue.approved_help_types = issue_request.approved_help_types
        self._sync_primary_image(issue=issue, issue_request=issue_request)
        self._db.flush()
        self._db.refresh(issue)
        return issue

    def _sync_primary_image(
        self,
        *,
        issue: Issue,
        issue_request: IssueRequest,
    ) -> None:
        attachment = self._db.scalar(
            select(IssueRequestAttachment)
            .where(
                IssueRequestAttachment.issue_request_id == issue_request.id,
                IssueRequestAttachment.attachment_type == IssueRequestAttachmentType.IMAGE,
                *_public_evidence_filters(),
            )
            .order_by(desc(IssueRequestAttachment.created_at))
        )
        if attachment is None:
            issue.primary_image_storage_key = None
            issue.primary_image_file_name = None
            issue.primary_image_content_type = None
            return

        issue.primary_image_storage_key = attachment.storage_key
        issue.primary_image_file_name = attachment.file_name
        issue.primary_image_content_type = attachment.content_type


def _normalize_scope_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip().lower()


def _public_evidence_filters():
    return (
        IssueRequestAttachment.status.in_(
            [
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            ]
        ),
        IssueRequestAttachment.visibility == IssueRequestAttachmentVisibility.PUBLIC,
    )
