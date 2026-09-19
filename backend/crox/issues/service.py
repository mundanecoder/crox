import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import PurePosixPath
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from crox.audit_logs.repository import AuditLogRepository
from crox.authz import checker
from crox.authz.context import ActorContext
from crox.authz.features import AuthzAction, AuthzFeature
from crox.capabilities.repository import CapabilityRepository
from crox.core.config import Settings
from crox.core.rate_limit import NoopRateLimiter, RateLimiter
from crox.issue_requests.models import (
    IssueClipPolicy,
    IssueCommentPolicy,
    IssueOwnershipMode,
    IssueRequest,
)
from crox.issue_requests.models import IssueRequestAttachment
from crox.moderators.models import ModeratorAction
from crox.moderators.repository import ModeratorRepository
from crox.notifications.service import NotificationService
from crox.issues.models import (
    Issue,
    IssueComment,
    IssueContentReportStatus,
    IssueCommentStatus,
    IssueHelpApplicationStatus,
    IssueSignal,
    IssueSignalType,
    IssueStatus,
    IssueVideoUpdate,
    IssueVideoUpdateStatus,
)
from crox.issues.repository import IssueRepository
from crox.issues.schemas import (
    IssueChallengeCreate,
    IssueChallengeReview,
    IssueCommentCreate,
    IssueCommentReview,
    IssueContentReportTargetAction,
    IssueContentReportReview,
    IssueHelpApplicationCreate,
    IssueHelpApplicationReview,
    IssueHelpAssignmentCreate,
    IssueRoomPolicyUpdate,
    IssueReportCreate,
    IssueSignalCreate,
    IssueStatusUpdate,
    IssueVideoUpdateCreate,
    IssueVideoUpdateDelete,
    IssueVideoUpdateFinalize,
    IssueVideoUpdateReportCreate,
    IssueVideoUpdateReview,
    IssueVideoUpdateUploadCreate,
)
from crox.participation.service import (
    CommentAllowanceResult,
    InsufficientCommentAllowance,
    ParticipationService,
)
from crox.storage import StorageConfigurationError, StorageSigner
from crox.users.models import PlatformRole, ProfileVisibility, User


ALLOWED_VIDEO_UPDATE_CONTENT_TYPES = {
    "video/mp4",
    "video/webm",
    "video/quicktime",
}
MAX_VIDEO_UPDATE_SOURCE_SIZE_BYTES = 10 * 1024 * 1024
MAX_VIDEO_UPDATE_PUBLISHED_SIZE_BYTES = 8 * 1024 * 1024
MAX_VIDEO_UPDATE_DURATION_SECONDS = 60
VIDEO_UPDATE_PUBLISHED_MAX_HEIGHT = 480
VIDEO_UPDATE_REVIEW_ESCALATION_REPORT_THRESHOLD = 5
PUBLIC_VIDEO_UPDATE_STATUSES = {
    IssueVideoUpdateStatus.APPROVED,
    IssueVideoUpdateStatus.PUBLISHED,
}


@dataclass(frozen=True, slots=True)
class CommentCreationResult:
    comment: IssueComment
    issue: Issue
    allowance: CommentAllowanceResult
    replayed: bool


class IssueService:
    def __init__(
        self,
        db: Session,
        *,
        rate_limiter: RateLimiter | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._db = db
        self._repository = IssueRepository(db)
        self._rate_limiter = rate_limiter or NoopRateLimiter()
        self._settings = settings or Settings()

    def list_published(self) -> list[Issue]:
        return self._repository.list_published()

    def list_moderation_issues(
        self,
        *,
        actor: ActorContext,
        limit: int,
        offset: int,
        search: str | None,
        status_filter: IssueStatus | None,
    ):
        actor_role = PlatformRole(actor.platform_role)
        if actor_role in {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}:
            creator_user_id = None
            review_scope_filters = None
        elif actor_role == PlatformRole.MODERATOR:
            creator_user_id = actor.user_id
            review_scope_filters = None
        elif checker.can(
            actor,
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
            self._repository.db,
        ):
            creator_user_id = None
            review_scope_filters = self._review_scope_filters_for_actor(actor)
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view issue room moderation.",
            )
        return self._repository.list_moderation_page(
            limit=limit,
            offset=offset,
            search=search,
            status_filter=status_filter,
            creator_user_id=creator_user_id,
            review_scope_filters=review_scope_filters,
        )

    def get_by_slug(self, slug: str) -> Issue:
        return self._get_public_issue_by_slug(slug)

    def update_issue_status_for_actor(
        self,
        *,
        slug: str,
        actor: ActorContext,
        payload: IssueStatusUpdate,
    ) -> Issue:
        issue = self._repository.get_any_by_slug(slug)
        if issue is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue not found.",
            )
        self._ensure_actor_can_manage_issue_room(actor=actor, issue=issue)
        reason = payload.reason.strip()
        if not reason:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="A reason is required when changing issue visibility.",
            )
        issue.status = payload.status
        return self._repository.save_issue(issue)

    def update_issue_room_policy_for_actor(
        self,
        *,
        slug: str,
        actor: ActorContext,
        payload: IssueRoomPolicyUpdate,
    ) -> Issue:
        issue = self._repository.get_any_by_slug(slug)
        if issue is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue not found.",
            )
        self._ensure_actor_can_manage_issue_room(actor=actor, issue=issue)

        reason = payload.reason.strip()
        if not reason:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="A reason is required when changing room policy.",
            )

        previous_policy = {
            "ownership_mode": issue.ownership_mode,
            "comments_policy": issue.comments_policy,
            "evidence_policy": issue.evidence_policy,
            "clips_policy": issue.clips_policy,
            "creator_identity_policy": issue.creator_identity_policy,
        }
        issue.ownership_mode = payload.ownership_mode
        issue.comments_policy = payload.comments_policy
        issue.evidence_policy = payload.evidence_policy
        issue.clips_policy = payload.clips_policy
        issue.creator_identity_policy = payload.creator_identity_policy
        if issue.source_issue_request_id is not None:
            source_issue_request = self._db.get(
                IssueRequest,
                issue.source_issue_request_id,
            )
            if source_issue_request is not None:
                source_issue_request.ownership_mode = payload.ownership_mode
                source_issue_request.comments_policy = payload.comments_policy
                source_issue_request.evidence_policy = payload.evidence_policy
                source_issue_request.clips_policy = payload.clips_policy
                source_issue_request.creator_identity_policy = (
                    payload.creator_identity_policy
                )
                self._db.add(source_issue_request)
        saved_issue = self._repository.save_issue(issue)
        AuditLogRepository(self._repository.db).record(
            event_type="issue.room_policy_updated",
            actor_user_id=actor.user_id,
            target_user_id=issue.creator_user_id,
            metadata_json={
                "issue_id": issue.id,
                "issue_slug": issue.slug,
                "previous_policy": previous_policy,
                "next_policy": {
                    "ownership_mode": saved_issue.ownership_mode,
                    "comments_policy": saved_issue.comments_policy,
                    "evidence_policy": saved_issue.evidence_policy,
                    "clips_policy": saved_issue.clips_policy,
                    "creator_identity_policy": saved_issue.creator_identity_policy,
                },
                "reason": reason,
            },
        )
        return saved_issue

    def get_creator(self, issue: Issue):
        return self._repository.get_creator(issue)

    def list_approved_evidence(self, issue: Issue) -> list[IssueRequestAttachment]:
        return self._repository.list_approved_evidence(issue)

    def count_visible_comments(self, issue: Issue) -> int:
        return self._repository.count_visible_comments(issue)

    def list_visible_comments(self, issue: Issue):
        return self._repository.list_visible_comments(issue)

    def count_accepted_challenges(self, issue: Issue) -> int:
        return self._repository.count_accepted_challenges(issue)

    def list_accepted_challenges(self, issue: Issue):
        return self._repository.list_accepted_challenges(issue)

    def list_public_activity(self, issue: Issue):
        return self._repository.list_public_activity(issue=issue)

    def list_active_help_assignments(self, issue: Issue):
        return self._repository.list_active_help_assignments(issue)

    def list_comment_review_queue(self, *, limit: int, offset: int):
        return self._repository.list_comment_review_queue_page(
            limit=limit,
            offset=offset,
        )

    def list_challenge_review_queue(self, *, limit: int, offset: int):
        return self._repository.list_challenge_review_queue_page(
            limit=limit,
            offset=offset,
        )

    def list_help_application_review_queue(self, *, limit: int, offset: int):
        return self._repository.list_help_application_review_queue_page(
            limit=limit,
            offset=offset,
        )

    def create_help_application_for_actor(
        self,
        *,
        slug: str,
        actor: ActorContext,
        payload: IssueHelpApplicationCreate,
    ):
        issue = self._get_public_issue_by_slug(slug)
        self._require_approved_help_type(issue=issue, help_type=payload.help_type)
        note = payload.note.strip()
        credential_note = payload.credential_note.strip()
        if not note:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Help offer note is required.",
            )

        existing = self._repository.get_existing_help_application(
            issue=issue,
            applicant_user_id=actor.user_id,
            help_type=payload.help_type,
        )
        if existing is not None:
            return existing, issue, self._require_user(actor.user_id)

        application = self._repository.create_help_application(
            issue=issue,
            applicant_user_id=actor.user_id,
            help_type=payload.help_type,
            note=note,
            credential_note=credential_note,
        )
        return application, issue, self._require_user(actor.user_id)

    def review_help_application_for_actor(
        self,
        *,
        application_id: str,
        reviewer: ActorContext,
        payload: IssueHelpApplicationReview,
    ):
        row = self._repository.get_help_application_with_issue(application_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Help application not found.",
            )
        application, issue, applicant = row
        self._require_approved_help_type(issue=issue, help_type=application.help_type)
        application.status = payload.status
        application.review_reason = payload.review_reason.strip() or None
        application.reviewed_by_user_id = reviewer.user_id
        application.reviewed_at = datetime.now(UTC)
        saved_application = self._repository.save_help_application(application)
        if saved_application.status == IssueHelpApplicationStatus.APPROVED:
            self._repository.create_or_restore_help_assignment(
                issue=issue,
                helper_user_id=applicant.id,
                help_type=application.help_type,
                assigned_by_user_id=reviewer.user_id,
                source_application_id=application.id,
            )
        return saved_application, issue, applicant

    def assign_help_for_actor(
        self,
        *,
        slug: str,
        actor: ActorContext,
        payload: IssueHelpAssignmentCreate,
    ):
        issue = self._get_public_issue_by_slug(slug)
        self._require_approved_help_type(issue=issue, help_type=payload.help_type)
        helper = self._repository.get_user_by_id(payload.user_id)
        if helper is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Helper user not found.",
            )
        assignment = self._repository.create_or_restore_help_assignment(
            issue=issue,
            helper_user_id=helper.id,
            help_type=payload.help_type,
            assigned_by_user_id=actor.user_id,
        )
        return assignment, helper

    def create_challenge_for_actor(
        self,
        *,
        slug: str,
        actor: ActorContext,
        payload: IssueChallengeCreate,
    ):
        issue = self._get_public_issue_by_slug(slug)
        reason = payload.reason.strip()
        details = payload.details.strip()
        evidence_note = payload.evidence_note.strip()
        if not reason:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Challenge reason is required.",
            )
        if not details:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Challenge details are required.",
            )
        return self._repository.create_challenge(
            issue=issue,
            challenger_user_id=actor.user_id,
            reason=reason,
            details=details,
            evidence_note=evidence_note,
        )

    def review_challenge_for_actor(
        self,
        *,
        challenge_id: str,
        reviewer: ActorContext,
        payload: IssueChallengeReview,
    ):
        row = self._repository.get_challenge_with_issue(challenge_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Challenge not found.",
            )
        challenge, issue, challenger = row
        challenge.status = payload.status
        challenge.review_reason = payload.review_reason.strip() or None
        challenge.reviewed_by_user_id = reviewer.user_id
        challenge.reviewed_at = datetime.now(UTC)
        saved_challenge = self._repository.save_challenge(challenge)
        return saved_challenge, issue, challenger

    def create_comment_for_actor(
        self,
        *,
        slug: str,
        actor: ActorContext,
        payload: IssueCommentCreate,
        idempotency_key: str,
    ) -> CommentCreationResult:
        body = payload.body.strip()
        if not body:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Comment cannot be empty.",
            )
        idempotency_key = idempotency_key.strip()
        if not idempotency_key:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Idempotency-Key cannot be blank.",
            )
        self._repository.lock_user(actor.user_id)
        existing = self._repository.get_comment_by_idempotency_key(
            author_user_id=actor.user_id,
            idempotency_key=idempotency_key,
        )
        if existing is not None:
            issue = self._repository.get_issue_by_id(existing.issue_id)
            if issue is None:
                raise RuntimeError("idempotent comment issue is missing")
            if issue.slug != slug:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Idempotency key was already used for a different comment request.",
                )
        else:
            issue = self._get_public_issue_by_slug(slug)
        comment_status = self._comment_status_for_actor(actor=actor, issue=issue)
        fingerprint = _comment_request_fingerprint(
            issue_id=issue.id,
            body=body,
            parent_comment_id=payload.parent_comment_id,
        )
        if existing is not None:
            if existing.request_fingerprint != fingerprint:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Idempotency key was already used for a different comment request.",
                )
            allowance = ParticipationService(self._db).get_comment_action_result(
                user_id=actor.user_id,
                idempotency_key=idempotency_key,
            )
            return CommentCreationResult(
                comment=existing,
                issue=issue,
                allowance=allowance,
                replayed=True,
            )
        limit_result = self._rate_limiter.check(
            key=f"discussion-comments:{actor.user_id}",
            limit=self._settings.discussion_comment_limit,
            window_seconds=self._settings.discussion_comment_window_seconds,
        )
        if not limit_result.allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Comment credit limit reached. Try again later.",
                headers=_retry_after_header(limit_result.retry_after_seconds),
            )
        parent_comment_id = payload.parent_comment_id
        if parent_comment_id is not None:
            parent = self._repository.get_comment_with_issue(parent_comment_id)
            if parent is None or parent[1].id != issue.id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Parent comment not found.",
                )
            if parent[0].status != IssueCommentStatus.VISIBLE:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Replies can only be added to visible comments.",
                )
            if self._comment_depth(parent[0]) >= 3:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Reply limit reached for this thread.",
                )

        comment = self._repository.create_comment(
            issue=issue,
            author_user_id=actor.user_id,
            body=body,
            parent_comment_id=parent_comment_id,
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            comment_status=comment_status,
        )
        try:
            allowance = ParticipationService(self._db).record_comment_action(
                user_id=actor.user_id,
                comment_id=comment.id,
                idempotency_key=idempotency_key,
            )
        except InsufficientCommentAllowance as error:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Comment allowance exhausted. Try again after it replenishes.",
            ) from error
        return CommentCreationResult(
            comment=comment,
            issue=issue,
            allowance=allowance,
            replayed=False,
        )

    def review_comment_for_actor(
        self,
        *,
        comment_id: str,
        reviewer: ActorContext,
        payload: IssueCommentReview,
    ):
        row = self._repository.get_comment_with_issue(comment_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )
        comment, issue, author = row
        comment.status = payload.status
        comment.review_reason = payload.review_reason.strip() or None
        comment.reviewed_by_user_id = reviewer.user_id
        comment.reviewed_at = datetime.now(UTC)
        saved_comment = self._repository.save_comment(comment)
        return saved_comment, issue, author

    def delete_comment_for_actor(
        self,
        *,
        comment_id: str,
        actor: ActorContext,
    ):
        row = self._repository.get_comment_with_issue(comment_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )
        comment, issue, author = row
        if comment.author_user_id != actor.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the comment author can delete this comment.",
            )
        if comment.status in {IssueCommentStatus.HIDDEN, IssueCommentStatus.REJECTED}:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )
        if comment.status != IssueCommentStatus.DELETED:
            comment.status = IssueCommentStatus.DELETED
            comment.review_reason = "Deleted by author."
            comment.reviewed_at = datetime.now(UTC)
            AuditLogRepository(self._repository.db).record(
                event_type="issue_comment.deleted",
                actor_user_id=actor.user_id,
                target_user_id=author.id,
                metadata_json={
                    "issue_id": issue.id,
                    "issue_slug": issue.slug,
                    "comment_id": comment.id,
                },
            )
        saved_comment = self._repository.save_comment(comment)
        return saved_comment, issue, author

    def support_comment_for_actor(
        self,
        *,
        comment_id: str,
        actor: ActorContext,
    ):
        row = self._repository.get_visible_comment_with_issue(comment_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )
        comment, issue, author = row
        saved_comment = self._repository.add_comment_support(
            comment=comment,
            user_id=actor.user_id,
        )
        return saved_comment, issue, author

    def unsupport_comment_for_actor(
        self,
        *,
        comment_id: str,
        actor: ActorContext,
    ):
        row = self._repository.get_visible_comment_with_issue(comment_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )
        comment, issue, author = row
        saved_comment = self._repository.remove_comment_support(
            comment=comment,
            user_id=actor.user_id,
        )
        return saved_comment, issue, author

    def support_evidence_for_actor(
        self,
        *,
        attachment_id: str,
        actor: ActorContext,
    ):
        row = self._repository.get_public_evidence_with_issue(attachment_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evidence file not found.",
            )
        attachment, _issue = row
        return self._repository.add_evidence_support(
            attachment=attachment,
            user_id=actor.user_id,
        )

    def unsupport_evidence_for_actor(
        self,
        *,
        attachment_id: str,
        actor: ActorContext,
    ):
        row = self._repository.get_public_evidence_with_issue(attachment_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evidence file not found.",
            )
        attachment, _issue = row
        return self._repository.remove_evidence_support(
            attachment=attachment,
            user_id=actor.user_id,
        )

    def get_public_evidence(self, attachment_id: str):
        row = self._repository.get_public_evidence_with_issue(attachment_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evidence file not found.",
            )
        attachment, _issue = row
        return attachment

    def get_public_primary_image(self, slug: str):
        issue = self._get_public_issue_by_slug(slug)
        attachment = self._repository.get_current_public_primary_image(issue)
        if attachment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue image not found.",
            )
        return attachment

    def get_engagement_for_actor(self, *, slug: str, actor: ActorContext) -> dict[str, object]:
        issue = self._get_public_issue_by_slug(slug)
        return {
            "watcher_count": issue.watcher_count,
            "affected_count": issue.affected_count,
            "is_watching": self._repository.has_watch(
                issue_id=issue.id,
                user_id=actor.user_id,
            ),
            "is_affected": self._repository.has_affected_marker(
                issue_id=issue.id,
                user_id=actor.user_id,
            ),
        }

    def get_signals_for_actor(
        self, *, slug: str, actor: ActorContext | None = None
    ) -> dict[str, object]:
        issue = self._get_public_issue_by_slug(slug)
        window_ends_at = self._signal_window_ends_at(issue)
        signals = self._repository.list_signals(issue)
        my_signal = (
            self._repository.get_signal_for_user(issue=issue, user_id=actor.user_id)
            if actor is not None
            else None
        )
        return {
            "issue": issue,
            "window_ends_at": window_ends_at,
            "is_window_open": self._is_signal_window_open(issue),
            "my_signal": my_signal,
            "counts": self._repository.count_signals_by_type(issue),
            "recent_signals": signals[:20],
        }

    def create_signal_for_actor(
        self, *, slug: str, actor: ActorContext, payload: IssueSignalCreate
    ) -> IssueSignal:
        issue = self._get_public_issue_by_slug(slug)
        if not self._is_signal_window_open(issue):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Community signal window has ended.",
            )
        return self._repository.upsert_signal(
            issue=issue,
            user_id=actor.user_id,
            signal_type=payload.signal_type,
            message=payload.message,
        )

    def list_approved_video_updates(self, *, limit: int, offset: int):
        return self._repository.list_approved_video_updates_page(
            limit=limit,
            offset=offset,
        )

    def list_approved_video_updates_for_issue(self, *, slug: str):
        issue = self._get_public_issue_by_slug(slug)
        return issue, self._repository.list_approved_video_updates_for_issue(issue)

    def count_video_update_reports(self, video_update_id: str) -> int:
        return self._repository.count_video_update_reports(video_update_id)

    def list_video_update_moderation_queue(
        self,
        *,
        limit: int,
        offset: int,
        status_filter: IssueVideoUpdateStatus | None,
    ):
        return self._repository.list_video_update_moderation_page(
            limit=limit,
            offset=offset,
            status_filter=status_filter,
        )

    def list_my_video_updates(
        self,
        *,
        actor: ActorContext,
        limit: int,
        offset: int,
    ):
        return self._repository.list_video_updates_for_creator_page(
            creator_user_id=actor.user_id,
            limit=limit,
            offset=offset,
        )

    def list_content_report_moderation_queue(
        self,
        *,
        limit: int,
        offset: int,
        status_filter: IssueContentReportStatus | None,
        target_type: str | None,
    ):
        self._validate_content_report_target_type(target_type)
        return self._repository.list_content_report_moderation_page(
            limit=limit,
            offset=offset,
            status_filter=status_filter,
            target_type=target_type,
        )

    def get_content_report_moderation_item(
        self,
        *,
        target_type: str,
        report_id: str,
    ):
        self._validate_content_report_target_type(target_type)
        items, _total = self._repository.list_content_report_moderation_page(
            limit=1,
            offset=0,
            status_filter=None,
            target_type=target_type,
            report_id=report_id,
        )
        if not items:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found.",
            )
        return items[0]

    def review_content_report_for_actor(
        self,
        *,
        target_type: str,
        report_id: str,
        reviewer: ActorContext,
        payload: IssueContentReportReview,
    ) -> None:
        self._validate_content_report_target_type(target_type)
        found = self._repository.resolve_content_report(
            target_type=target_type,
            report_id=report_id,
            reviewer_user_id=reviewer.user_id,
            status=payload.status,
            review_reason=payload.review_reason,
        )
        if not found:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found.",
            )

    def apply_content_report_action_for_actor(
        self,
        *,
        target_type: str,
        report_id: str,
        reviewer: ActorContext,
        payload: IssueContentReportTargetAction,
    ) -> None:
        self._validate_content_report_target_type(target_type)
        action = payload.action
        report_item = self.get_content_report_moderation_item(
            target_type=target_type,
            report_id=report_id,
        )
        reason = payload.reason.strip()
        target_user_id: str | None = None
        if action == "restore" and target_type != "video_update":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only clips can be restored from the report queue.",
            )

        if target_type == "issue":
            issue = self._repository.get_any_by_slug(str(report_item["issue_slug"]))
            if issue is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Issue not found.",
                )
            issue.status = IssueStatus.ARCHIVED
            target_user_id = issue.creator_user_id
            self._repository.save_issue(issue)
        elif target_type == "comment":
            row = self._repository.get_comment_with_issue(str(report_item["target_id"]))
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Comment not found.",
                )
            comment, _issue, author = row
            comment.status = IssueCommentStatus.HIDDEN
            comment.review_reason = reason
            comment.reviewed_by_user_id = reviewer.user_id
            comment.reviewed_at = datetime.now(UTC)
            target_user_id = author.id
            self._repository.save_comment(comment)
        elif target_type == "video_update":
            row = self._repository.get_video_update_with_issue(
                str(report_item["target_id"])
            )
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Video update not found.",
                )
            video_update, _issue, creator = row
            if action == "restore":
                video_update.status = IssueVideoUpdateStatus.APPROVED
            else:
                video_update.status = IssueVideoUpdateStatus.HIDDEN
            video_update.review_reason = reason
            video_update.reviewed_by_user_id = reviewer.user_id
            video_update.reviewed_at = datetime.now(UTC)
            target_user_id = creator.id
            self._repository.save_video_update(video_update)

        found = self._repository.resolve_content_report(
            target_type=target_type,
            report_id=report_id,
            reviewer_user_id=reviewer.user_id,
            status=IssueContentReportStatus.ACTIONED,
            review_reason=reason,
        )
        if not found:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found.",
            )

        if action == "hide" and target_user_id is not None and target_user_id != reviewer.user_id:
            NotificationService(self._repository.db).notify_reported_content_hidden(
                user_id=target_user_id,
                target_type=target_type,
                target_id=str(report_item["target_id"]),
                issue_slug=str(report_item["issue_slug"]),
                issue_title=str(report_item["issue_title"]),
                report_id=report_id,
                reason=reason,
            )

        AuditLogRepository(self._repository.db).record(
            event_type=f"content_report.target_{'restored' if action == 'restore' else 'hidden'}",
            actor_user_id=reviewer.user_id,
            target_user_id=target_user_id,
            metadata_json={
                "report_id": report_id,
                "target_type": target_type,
                "target_id": str(report_item["target_id"]),
                "issue_id": str(report_item["issue_id"]),
                "issue_slug": str(report_item["issue_slug"]),
                "action": action,
                "reason": reason,
            },
        )

    def create_video_update_upload_url(
        self,
        *,
        slug: str,
        actor: ActorContext,
        payload: IssueVideoUpdateUploadCreate,
        storage_signer: StorageSigner,
    ):
        issue = self._get_public_issue_by_slug(slug)
        self._require_video_upload_allowed(actor=actor, issue=issue)
        self._validate_video_update_file(
            content_type=payload.content_type,
            size_bytes=payload.size_bytes,
        )
        storage_key = self._build_video_update_storage_key(
            issue_id=issue.id,
            file_name=payload.file_name,
        )
        video_update = self._repository.create_video_update_upload_session(
            issue=issue,
            creator_user_id=actor.user_id,
            raw_object_key=storage_key,
            video_file_name=payload.file_name.strip(),
            video_content_type=payload.content_type.strip(),
            source_size_bytes=payload.size_bytes,
        )
        try:
            presigned = storage_signer.create_upload_url(
                storage_key=storage_key,
                content_type=payload.content_type,
                expires_in_seconds=900,
            )
        except StorageConfigurationError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc
        return presigned, video_update

    def finalize_video_update_for_actor(
        self,
        *,
        video_update_id: str,
        actor: ActorContext,
        payload: IssueVideoUpdateFinalize,
    ):
        row = self._repository.get_video_update_with_issue(video_update_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Video update not found.",
            )
        video_update, issue, creator = row
        if video_update.creator_user_id != actor.user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Video update not found.",
            )
        if video_update.status != IssueVideoUpdateStatus.UPLOADING:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Video update upload has already been finalized.",
            )

        title = payload.title.strip()
        caption = payload.caption.strip()
        if not title:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Video update title is required.",
            )
        self._validate_video_update_dimensions(
            width=payload.video_width,
            height=payload.video_height,
        )
        if (
            payload.duration_seconds is not None
            and payload.duration_seconds > MAX_VIDEO_UPDATE_DURATION_SECONDS
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Video updates must be 60 seconds or shorter.",
            )

        video_update.title = title
        video_update.caption = caption
        video_update.video_width = payload.video_width
        video_update.video_height = payload.video_height
        video_update.duration_seconds = payload.duration_seconds
        video_update.status = IssueVideoUpdateStatus.PROCESSING
        self._repository.save_video_update(video_update)
        return video_update, issue, creator

    def create_video_update_for_actor(
        self,
        *,
        slug: str,
        actor: ActorContext,
        payload: IssueVideoUpdateCreate,
    ) -> IssueVideoUpdate:
        issue = self._get_public_issue_by_slug(slug)
        self._require_video_upload_allowed(actor=actor, issue=issue)
        title = payload.title.strip()
        caption = payload.caption.strip()
        if not title:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Video update title is required.",
            )
        self._validate_video_update_file(
            content_type=payload.video_content_type,
            size_bytes=payload.video_size_bytes,
        )
        self._validate_video_update_dimensions(
            width=payload.video_width,
            height=payload.video_height,
        )
        if (
            payload.duration_seconds is not None
            and payload.duration_seconds > MAX_VIDEO_UPDATE_DURATION_SECONDS
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Video updates must be 60 seconds or shorter.",
            )
        expected_prefix = f"issue-video-updates/{issue.id}/"
        if not payload.video_storage_key.startswith(expected_prefix):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Video upload does not belong to this issue.",
            )
        return self._repository.create_video_update(
            issue=issue,
            creator_user_id=actor.user_id,
            title=title,
            caption=caption,
            video_storage_key=payload.video_storage_key,
            video_file_name=payload.video_file_name,
            video_content_type=payload.video_content_type,
            video_size_bytes=payload.video_size_bytes,
            video_width=payload.video_width,
            video_height=payload.video_height,
            duration_seconds=payload.duration_seconds,
        )

    def report_video_update_for_actor(
        self,
        *,
        video_update_id: str,
        actor: ActorContext,
        payload: IssueVideoUpdateReportCreate,
    ):
        row = self._repository.get_video_update_with_issue(video_update_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Video update not found.",
            )
        video_update, issue, creator = row
        if video_update.status not in PUBLIC_VIDEO_UPDATE_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Video update not found.",
            )
        reporter = self._require_user(actor.user_id)
        if video_update.creator_user_id == actor.user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot report your own clip.",
            )
        report = self._repository.upsert_video_update_report(
            video_update_id=video_update.id,
            reporter_user_id=actor.user_id,
            reason=payload.reason,
            message=payload.message or None,
        )
        self._escalate_reported_video_update_if_needed(
            video_update=video_update,
            issue=issue,
            creator=creator,
            triggered_by_user_id=actor.user_id,
        )
        return report, video_update, issue, reporter

    def report_issue_for_actor(
        self,
        *,
        slug: str,
        actor: ActorContext,
        payload: IssueReportCreate,
    ):
        issue = self._get_public_issue_by_slug(slug)
        reporter = self._require_user(actor.user_id)
        report = self._repository.upsert_issue_report(
            issue_id=issue.id,
            reporter_user_id=actor.user_id,
            reason=payload.reason,
            message=payload.message or None,
        )
        return report, issue, reporter

    def report_comment_for_actor(
        self,
        *,
        comment_id: str,
        actor: ActorContext,
        payload: IssueReportCreate,
    ):
        row = self._repository.get_visible_comment_with_issue(comment_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )
        comment, issue, _author = row
        reporter = self._require_user(actor.user_id)
        report = self._repository.upsert_comment_report(
            comment_id=comment.id,
            reporter_user_id=actor.user_id,
            reason=payload.reason,
            message=payload.message or None,
        )
        return report, comment, issue, reporter

    def review_video_update_for_actor(
        self,
        *,
        video_update_id: str,
        reviewer: ActorContext,
        payload: IssueVideoUpdateReview,
    ):
        row = self._repository.get_video_update_with_issue(video_update_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Video update not found.",
            )
        video_update, issue, creator = row
        video_update.status = payload.status
        video_update.review_reason = payload.review_reason or None
        video_update.reviewed_by_user_id = reviewer.user_id
        video_update.reviewed_at = datetime.now(UTC)
        if payload.status in PUBLIC_VIDEO_UPDATE_STATUSES:
            video_update.published_at = video_update.published_at or datetime.now(UTC)
        self._repository.save_video_update(video_update)
        return video_update, issue, creator

    def delete_video_update_for_actor(
        self,
        *,
        video_update_id: str,
        reviewer: ActorContext,
        payload: IssueVideoUpdateDelete,
    ) -> None:
        row = self._repository.get_video_update_with_issue(video_update_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Video update not found.",
            )
        video_update, issue, creator = row
        AuditLogRepository(self._repository.db).record(
            event_type="issue_video_update.deleted",
            actor_user_id=reviewer.user_id,
            target_user_id=creator.id,
            metadata_json={
                "video_update_id": video_update.id,
                "issue_id": issue.id,
                "issue_slug": issue.slug,
                "status": video_update.status,
                "reason": payload.reason,
                "video_storage_key": video_update.video_storage_key,
            },
        )
        self._repository.delete_video_update(video_update)

    def delete_own_video_update_for_actor(
        self,
        *,
        video_update_id: str,
        actor: ActorContext,
        payload: IssueVideoUpdateDelete,
    ) -> None:
        row = self._repository.get_video_update_with_issue(video_update_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Video update not found.",
            )
        video_update, issue, _creator = row
        if video_update.creator_user_id != actor.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot delete this video update.",
            )

        AuditLogRepository(self._repository.db).record(
            event_type="issue_video_update.deleted_by_creator",
            actor_user_id=actor.user_id,
            target_user_id=actor.user_id,
            metadata_json={
                "video_update_id": video_update.id,
                "issue_id": issue.id,
                "issue_slug": issue.slug,
                "status": video_update.status,
                "reason": payload.reason,
                "video_storage_key": video_update.video_storage_key,
            },
        )
        self._repository.delete_video_update(video_update)

    def watch_issue_for_actor(self, *, slug: str, actor: ActorContext) -> Issue:
        issue = self._get_public_issue_by_slug(slug)
        return self._repository.add_watch(issue=issue, user_id=actor.user_id)

    def unwatch_issue_for_actor(self, *, slug: str, actor: ActorContext) -> Issue:
        issue = self._get_public_issue_by_slug(slug)
        return self._repository.remove_watch(issue=issue, user_id=actor.user_id)

    def mark_affected_for_actor(self, *, slug: str, actor: ActorContext) -> Issue:
        issue = self._get_public_issue_by_slug(slug)
        return self._repository.add_affected_marker(issue=issue, user_id=actor.user_id)

    def unmark_affected_for_actor(self, *, slug: str, actor: ActorContext) -> Issue:
        issue = self._get_public_issue_by_slug(slug)
        return self._repository.remove_affected_marker(
            issue=issue,
            user_id=actor.user_id,
        )

    def _signal_window_ends_at(self, issue: Issue) -> datetime:
        return issue.signal_window_ends_at or issue.created_at + timedelta(hours=24)

    def _is_signal_window_open(self, issue: Issue) -> bool:
        window_ends_at = self._signal_window_ends_at(issue)
        if window_ends_at.tzinfo is None:
            window_ends_at = window_ends_at.replace(tzinfo=UTC)
        return datetime.now(UTC) < window_ends_at

    def _comment_depth(self, comment: IssueComment) -> int:
        depth = 1
        current = comment
        seen = {comment.id}
        while current.parent_comment_id is not None:
            parent = self._repository.get_comment_with_issue(current.parent_comment_id)
            if parent is None or parent[0].id in seen:
                break
            current = parent[0]
            seen.add(current.id)
            depth += 1
        return depth

    def publish_from_issue_request(
        self,
        *,
        issue_request: IssueRequest,
        reviewer: ActorContext,
    ) -> Issue:
        existing_issue = self._repository.get_by_source_issue_request_id(
            issue_request.id
        )
        if existing_issue is not None:
            return existing_issue

        return self._repository.create_from_issue_request(
            issue_request=issue_request,
            approved_by_user_id=reviewer.user_id,
            slug=self._unique_slug(issue_request.title),
        )

    def sync_from_issue_request(self, *, issue_request: IssueRequest) -> Issue | None:
        return self._repository.update_from_issue_request(issue_request=issue_request)

    def _unique_slug(self, title: str) -> str:
        base_slug = slugify(title)
        candidate = base_slug
        suffix = 2

        while self._repository.slug_exists(candidate):
            candidate = f"{base_slug}-{suffix}"
            suffix += 1

        return candidate

    def _get_public_issue_by_slug(self, slug: str) -> Issue:
        issue = self._repository.get_by_slug(slug)
        if issue is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue not found.",
            )
        return issue

    def _require_approved_help_type(self, *, issue: Issue, help_type: str) -> None:
        if help_type not in (issue.approved_help_types or []):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This help type is not approved for the issue.",
            )

    def _require_user(self, user_id: str):
        user = self._repository.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )
        return user

    def _require_video_upload_allowed(self, *, actor: ActorContext, issue: Issue) -> None:
        if issue.clips_policy == IssueClipPolicy.DISABLED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Clip uploads are disabled for this issue room.",
            )
        user = self._require_user(actor.user_id)
        now = datetime.now(UTC)
        blocked_at = user.video_upload_blocked_at
        paused_until = user.video_upload_paused_until
        if blocked_at is not None:
            reason = (
                user.video_upload_restriction_reason
                or "Video uploads are blocked pending moderator review."
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Video uploads are blocked. Reason: {reason}",
            )
        if paused_until is not None and paused_until.tzinfo is None:
            paused_until = paused_until.replace(tzinfo=UTC)
        if paused_until is not None and paused_until > now:
            reason = (
                user.video_upload_restriction_reason
                or "Video uploads are paused pending moderator review."
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Video uploads are paused until "
                    f"{paused_until.isoformat()}. Reason: {reason}"
                ),
            )

        actor_role = PlatformRole(actor.platform_role)
        if actor_role in {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}:
            return
        if issue.clips_policy == IssueClipPolicy.PUBLIC_AFTER_MODERATION:
            return
        if actor_role in {PlatformRole.MODERATOR, PlatformRole.SUPER_MODERATOR}:
            if issue.clips_policy not in {
                IssueClipPolicy.MODERATORS_ONLY,
                IssueClipPolicy.APPROVED_CONTRIBUTORS,
                IssueClipPolicy.PUBLIC_AFTER_MODERATION,
            }:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Clip uploads are disabled for this issue room.",
                )
            if not issue.state:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="This issue room is missing state scope for moderator clip uploads.",
                )
            allowed = ModeratorRepository(self._repository.db).can_user_perform_in_state(
                user_id=actor.user_id,
                action=ModeratorAction.CREATE_ISSUE_REQUESTS,
                state=issue.state,
                district=issue.district,
                topic=issue.topic,
            )
            if allowed:
                return
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only upload clips inside your moderator assignment.",
            )
        if CapabilityRepository(self._repository.db).can_user_create_video_for_issue(
            user_id=actor.user_id,
            issue=issue,
        ):
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Clip upload access is not enabled for this account.",
        )

    def _comment_status_for_actor(
        self,
        *,
        actor: ActorContext,
        issue: Issue,
    ) -> IssueCommentStatus:
        policy = IssueCommentPolicy(issue.comments_policy)
        actor_role = PlatformRole(actor.platform_role)
        is_admin = actor_role in {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}
        is_creator = issue.creator_user_id == actor.user_id

        if policy == IssueCommentPolicy.DISABLED:
            if is_admin:
                return IssueCommentStatus.VISIBLE
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Comments are disabled for this issue room.",
            )

        if policy == IssueCommentPolicy.PUBLIC_OPEN:
            return IssueCommentStatus.VISIBLE

        if policy == IssueCommentPolicy.PUBLIC_AFTER_MODERATION:
            if is_admin or self._actor_can_moderate_issue(actor=actor, issue=issue):
                return IssueCommentStatus.VISIBLE
            return IssueCommentStatus.PENDING_REVIEW

        if policy == IssueCommentPolicy.MODERATORS_ONLY:
            if is_admin or self._actor_can_moderate_issue(actor=actor, issue=issue):
                return IssueCommentStatus.VISIBLE
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only moderators can comment in this issue room.",
            )

        if policy == IssueCommentPolicy.APPROVED_CONTRIBUTORS:
            if (
                is_admin
                or self._actor_can_moderate_issue(actor=actor, issue=issue)
                or (
                    issue.ownership_mode == IssueOwnershipMode.PERSONAL_ISSUE
                    and is_creator
                )
            ):
                return IssueCommentStatus.VISIBLE
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only approved contributors can comment in this issue room.",
            )

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Comments are not available for this issue room.",
        )

    def _actor_can_moderate_issue(self, *, actor: ActorContext, issue: Issue) -> bool:
        actor_role = PlatformRole(actor.platform_role)
        if actor_role in {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}:
            return True
        if (
            actor_role in {PlatformRole.MODERATOR, PlatformRole.SUPER_MODERATOR}
            and issue.creator_user_id == actor.user_id
        ):
            return True
        if actor_role not in {PlatformRole.MODERATOR, PlatformRole.SUPER_MODERATOR}:
            return False
        if not issue.state:
            return False
        return ModeratorRepository(self._repository.db).can_user_perform_in_state(
            user_id=actor.user_id,
            action=ModeratorAction.REVIEW_ISSUE_REQUESTS,
            state=issue.state,
            district=issue.district,
            topic=issue.topic,
        )

    def _review_scope_filters_for_actor(
        self,
        actor: ActorContext,
    ) -> list[dict[str, object]] | None:
        actor_role = PlatformRole(actor.platform_role)
        if actor_role in {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}:
            return None
        if actor_role == PlatformRole.MODERATOR:
            return []
        if actor_role != PlatformRole.SUPER_MODERATOR:
            return []

        assignments = [
            assignment
            for assignment in ModeratorRepository(
                self._repository.db
            ).list_active_assignments_for_user(actor.user_id)
            if ModeratorAction.REVIEW_ISSUE_REQUESTS.value
            in (assignment.allowed_actions or [])
        ]
        if not assignments:
            return []

        return [
            {
                "state": assignment.state,
                "district": assignment.district,
                "topics": assignment.topics or [],
            }
            for assignment in assignments
        ]

    def _ensure_actor_can_manage_issue_room(
        self,
        *,
        actor: ActorContext,
        issue: Issue,
    ) -> None:
        actor_role = PlatformRole(actor.platform_role)
        is_moderator_creator = (
            actor_role in {PlatformRole.MODERATOR, PlatformRole.SUPER_MODERATOR}
            and issue.creator_user_id == actor.user_id
        )
        if is_moderator_creator:
            return

        if not checker.can(
            actor,
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
            self._repository.db,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to moderate this issue room.",
            )
        if self._actor_can_moderate_issue(actor=actor, issue=issue):
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only moderate issue rooms inside your assignment.",
        )

    def _escalate_reported_video_update_if_needed(
        self,
        *,
        video_update: IssueVideoUpdate,
        issue: Issue,
        creator: User,
        triggered_by_user_id: str,
    ) -> None:
        if video_update.status not in PUBLIC_VIDEO_UPDATE_STATUSES:
            return
        report_count = self._repository.count_pending_video_update_reporters(
            video_update.id
        )
        if report_count < VIDEO_UPDATE_REVIEW_ESCALATION_REPORT_THRESHOLD:
            return
        if video_update.report_escalated_at is not None:
            return

        now = datetime.now(UTC)
        reason = (
            f"Clip reached {report_count} public reports. "
            "Moderator review is required."
        )
        video_update.report_escalated_at = now
        video_update.report_escalation_reason = reason
        video_update.report_escalation_count = report_count
        self._repository.save_video_update(video_update)
        NotificationService(self._repository.db).notify_moderators_clip_report_escalated(
            creator_user_id=creator.id,
            video_update_id=video_update.id,
            issue_slug=issue.slug,
            issue_title=issue.title,
            reason=reason,
            report_count=report_count,
        )
        AuditLogRepository(self._repository.db).record(
            event_type="issue_video_update.report_escalated",
            actor_user_id=triggered_by_user_id,
            target_user_id=creator.id,
            metadata_json={
                "issue_id": issue.id,
                "issue_slug": issue.slug,
                "video_update_id": video_update.id,
                "report_count": report_count,
                "reason": reason,
            },
        )

    def _build_video_update_storage_key(self, *, issue_id: str, file_name: str) -> str:
        safe_name = PurePosixPath(file_name).name or "video-update"
        return f"issue-video-updates/{issue_id}/{uuid4()}-{safe_name}"

    def _validate_video_update_file(self, *, content_type: str, size_bytes: int) -> None:
        if content_type not in ALLOWED_VIDEO_UPDATE_CONTENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Video updates must be MP4, WebM, or MOV files.",
            )
        if size_bytes > MAX_VIDEO_UPDATE_SOURCE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Video updates must be 10 MB or smaller for the Product Hunt launch cap.",
            )

    def _validate_video_update_dimensions(self, *, width: int, height: int) -> None:
        if width <= 0 or height <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Video dimensions could not be read.",
            )

    def _validate_content_report_target_type(self, target_type: str | None) -> None:
        if target_type is None:
            return
        if target_type not in {"issue", "comment", "video_update"}:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Report target type must be issue, comment, or video_update.",
            )


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "issue"


def _retry_after_header(retry_after_seconds: int | None) -> dict[str, str] | None:
    if retry_after_seconds is None:
        return None
    return {"Retry-After": str(retry_after_seconds)}


def _comment_request_fingerprint(
    *, issue_id: str, body: str, parent_comment_id: str | None
) -> str:
    canonical = f"{issue_id}\0{body}\0{parent_comment_id or ''}"
    return sha256(canonical.encode()).hexdigest()
