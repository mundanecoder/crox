from fastapi import APIRouter, Depends, Header, Query, Request, Response, status
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.dependencies import (
    get_actor_context,
    get_unrestricted_actor_context,
    require_permission,
)
from crox.authz.features import AuthzAction, AuthzFeature
from crox.core.config import Settings
from crox.core.database import get_db
from crox.core.rate_limit import RateLimiter
from crox.issue_requests.models import IssueCreatorIdentityPolicy, IssueRequestAttachment
from crox.issues.models import (
    Issue,
    IssueCommentReport,
    IssueCommentStatus,
    IssueContentReportStatus,
    IssueReport,
    IssueSignal,
    IssueStatus,
    IssueVideoUpdate,
    IssueVideoUpdateReport,
    IssueVideoUpdateStatus,
)
from crox.issues.schemas import (
    IssueActivityResponse,
    IssueChallengeCreate,
    IssueChallengePageResponse,
    IssueChallengeResponse,
    IssueChallengeReview,
    IssueCommentCreate,
    IssueCommentPageResponse,
    IssueCommentReportResponse,
    IssueCommentResponse,
    IssueCommentReview,
    IssueContentReportPageResponse,
    IssueContentReportResponse,
    IssueContentReportTargetAction,
    IssueContentReportReview,
    IssueEngagementResponse,
    IssueEvidenceResponse,
    IssueHelpApplicationCreate,
    IssueHelpApplicationPageResponse,
    IssueHelpApplicationResponse,
    IssueHelpApplicationReview,
    IssueHelpAssignmentCreate,
    IssueHelpAssignmentResponse,
    IssuePageResponse,
    IssueReportCreate,
    IssueReportResponse,
    IssueRoomPolicyUpdate,
    IssueResponse,
    IssueSignalCreate,
    IssueSignalResponse,
    IssueSignalSummaryResponse,
    IssueStatusUpdate,
    IssueVideoUpdateCreate,
    IssueVideoUpdatePageResponse,
    IssueVideoUpdateReportResponse,
    IssueVideoUpdateResponse,
    IssueVideoUpdateUploadCreate,
    IssueVideoUpdateUploadResponse,
)
from crox.issues.service import IssueService
from crox.storage import StorageConfigurationError, StorageSigner
from crox.users.models import ProfileVisibility, User

router = APIRouter(prefix="/issues", tags=["issues"])


def get_storage_signer(request: Request) -> StorageSigner:
    return request.app.state.storage_signer


def get_rate_limiter(request: Request) -> RateLimiter:
    return request.app.state.rate_limiter


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


@router.get("", response_model=list[IssueResponse])
def list_issues(
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
):
    issue_service = IssueService(db)
    return [
        issue_response(
            issue=issue,
            creator=issue_service.get_creator(issue),
            evidence=issue_service.list_approved_evidence(issue),
            comments=issue_service.list_visible_comments(issue),
            comment_count=issue_service.count_visible_comments(issue),
            challenge_count=issue_service.count_accepted_challenges(issue),
            help_assignments=issue_service.list_active_help_assignments(issue),
            activity=issue_service.list_public_activity(issue),
            storage_signer=storage_signer,
        )
        for issue in issue_service.list_published()
    ]


@router.get("/moderation/all", response_model=IssuePageResponse)
def list_moderation_issues(
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, min_length=1, max_length=120),
    status_filter: IssueStatus | None = Query(default=None, alias="status"),
) -> IssuePageResponse:
    del actor
    issue_service = IssueService(db)
    issues, total = issue_service.list_moderation_issues(
        limit=limit,
        offset=offset,
        search=search,
        status_filter=status_filter,
    )
    return IssuePageResponse(
        items=[
            issue_response(
                issue=issue,
                creator=issue_service.get_creator(issue),
                evidence=issue_service.list_approved_evidence(issue),
                comment_count=issue_service.count_visible_comments(issue),
                challenge_count=issue_service.count_accepted_challenges(issue),
                help_assignments=issue_service.list_active_help_assignments(issue),
                storage_signer=storage_signer,
            )
            for issue in issues
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/moderation/{slug}/status", response_model=IssueResponse)
def update_moderation_issue_status(
    slug: str,
    payload: IssueStatusUpdate,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueResponse:
    issue_service = IssueService(db)
    issue = issue_service.update_issue_status_for_actor(
        slug=slug,
        actor=actor,
        payload=payload,
    )
    return issue_response(
        issue=issue,
        creator=issue_service.get_creator(issue),
        evidence=issue_service.list_approved_evidence(issue),
        comment_count=issue_service.count_visible_comments(issue),
        challenge_count=issue_service.count_accepted_challenges(issue),
        help_assignments=issue_service.list_active_help_assignments(issue),
        storage_signer=storage_signer,
    )


@router.patch("/moderation/{slug}/room-policy", response_model=IssueResponse)
def update_moderation_issue_room_policy(
    slug: str,
    payload: IssueRoomPolicyUpdate,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueResponse:
    issue_service = IssueService(db)
    issue = issue_service.update_issue_room_policy_for_actor(
        slug=slug,
        actor=actor,
        payload=payload,
    )
    return issue_response(
        issue=issue,
        creator=issue_service.get_creator(issue),
        evidence=issue_service.list_approved_evidence(issue),
        comment_count=issue_service.count_visible_comments(issue),
        challenge_count=issue_service.count_accepted_challenges(issue),
        help_assignments=issue_service.list_active_help_assignments(issue),
        storage_signer=storage_signer,
    )


@router.get(
    "/moderation/reports",
    response_model=IssueContentReportPageResponse,
)
def list_content_report_review_queue(
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: IssueContentReportStatus | None = Query(
        default=IssueContentReportStatus.PENDING_REVIEW,
        alias="status",
    ),
    target_type: str | None = Query(default=None),
) -> IssueContentReportPageResponse:
    del actor
    items, total = IssueService(db).list_content_report_moderation_queue(
        limit=limit,
        offset=offset,
        status_filter=status_filter,
        target_type=target_type,
    )
    return IssueContentReportPageResponse(
        items=[
            content_report_item_response(item, storage_signer=storage_signer)
            for item in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/moderation/reports/{target_type}/{report_id}",
    response_model=IssueContentReportResponse,
)
def review_content_report(
    target_type: str,
    report_id: str,
    payload: IssueContentReportReview,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueContentReportResponse:
    issue_service = IssueService(db)
    issue_service.review_content_report_for_actor(
        target_type=target_type,
        report_id=report_id,
        reviewer=actor,
        payload=payload,
    )
    return content_report_item_response(
        issue_service.get_content_report_moderation_item(
            target_type=target_type,
            report_id=report_id,
        ),
        storage_signer=storage_signer,
    )


@router.patch(
    "/moderation/reports/{target_type}/{report_id}/target-action",
    response_model=IssueContentReportResponse,
)
def apply_content_report_target_action(
    target_type: str,
    report_id: str,
    payload: IssueContentReportTargetAction,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueContentReportResponse:
    issue_service = IssueService(db)
    issue_service.apply_content_report_action_for_actor(
        target_type=target_type,
        report_id=report_id,
        reviewer=actor,
        payload=payload,
    )
    return content_report_item_response(
        issue_service.get_content_report_moderation_item(
            target_type=target_type,
            report_id=report_id,
        ),
        storage_signer=storage_signer,
    )


@router.post(
    "/comments/{comment_id}/reports",
    response_model=IssueCommentReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def report_issue_comment(
    comment_id: str,
    payload: IssueReportCreate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> IssueCommentReportResponse:
    report, comment, issue, reporter = IssueService(db).report_comment_for_actor(
        comment_id=comment_id,
        actor=actor,
        payload=payload,
    )
    return comment_report_response(
        report=report,
        comment=comment,
        issue=issue,
        reporter=reporter,
    )


@router.get("/{slug}", response_model=IssueResponse)
def get_issue(
    slug: str,
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
):
    issue_service = IssueService(db)
    issue = issue_service.get_by_slug(slug)
    return issue_response(
        issue=issue,
        creator=issue_service.get_creator(issue),
        evidence=issue_service.list_approved_evidence(issue),
        comments=issue_service.list_visible_comments(issue),
        comment_count=issue_service.count_visible_comments(issue),
        challenges=issue_service.list_accepted_challenges(issue),
        challenge_count=issue_service.count_accepted_challenges(issue),
        help_assignments=issue_service.list_active_help_assignments(issue),
        activity=issue_service.list_public_activity(issue),
        storage_signer=storage_signer,
    )


@router.post(
    "/{slug}/reports",
    response_model=IssueReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def report_issue(
    slug: str,
    payload: IssueReportCreate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> IssueReportResponse:
    report, issue, reporter = IssueService(db).report_issue_for_actor(
        slug=slug,
        actor=actor,
        payload=payload,
    )
    return issue_report_response(report=report, issue=issue, reporter=reporter)


@router.get("/{slug}/challenges", response_model=list[IssueChallengeResponse])
def list_issue_challenges(
    slug: str,
    db: Session = Depends(get_db),
) -> list[IssueChallengeResponse]:
    issue_service = IssueService(db)
    issue = issue_service.get_by_slug(slug)
    return [
        challenge_response(challenge=challenge, issue=issue, challenger=challenger)
        for challenge, challenger in issue_service.list_accepted_challenges(issue)
    ]


@router.post(
    "/{slug}/challenges",
    response_model=IssueChallengeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_challenge(
    slug: str,
    payload: IssueChallengeCreate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> IssueChallengeResponse:
    issue_service = IssueService(db)
    challenge = issue_service.create_challenge_for_actor(
        slug=slug,
        actor=actor,
        payload=payload,
    )
    issue = issue_service.get_by_slug(slug)
    return challenge_response(
        challenge=challenge,
        issue=issue,
        challenger_user_id=actor.user_id,
        challenger_display_name="You",
    )


@router.get("/challenges/review-queue", response_model=IssueChallengePageResponse)
def list_issue_challenge_review_queue(
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> IssueChallengePageResponse:
    del actor
    items, total = IssueService(db).list_challenge_review_queue(
        limit=limit,
        offset=offset,
    )
    return IssueChallengePageResponse(
        items=[
            challenge_response(
                challenge=challenge,
                issue=issue,
                challenger=challenger,
            )
            for challenge, issue, challenger in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/challenges/{challenge_id}/review", response_model=IssueChallengeResponse)
def review_issue_challenge(
    challenge_id: str,
    payload: IssueChallengeReview,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
) -> IssueChallengeResponse:
    challenge, issue, challenger = IssueService(db).review_challenge_for_actor(
        challenge_id=challenge_id,
        reviewer=actor,
        payload=payload,
    )
    return challenge_response(challenge=challenge, issue=issue, challenger=challenger)


@router.get(
    "/help-applications/review-queue",
    response_model=IssueHelpApplicationPageResponse,
)
def list_issue_help_application_review_queue(
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> IssueHelpApplicationPageResponse:
    del actor
    items, total = IssueService(db).list_help_application_review_queue(
        limit=limit,
        offset=offset,
    )
    return IssueHelpApplicationPageResponse(
        items=[
            help_application_response(
                application=application,
                issue=issue,
                applicant=applicant,
            )
            for application, issue, applicant in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/help-applications/{application_id}/review",
    response_model=IssueHelpApplicationResponse,
)
def review_issue_help_application(
    application_id: str,
    payload: IssueHelpApplicationReview,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
) -> IssueHelpApplicationResponse:
    application, issue, applicant = IssueService(db).review_help_application_for_actor(
        application_id=application_id,
        reviewer=actor,
        payload=payload,
    )
    return help_application_response(
        application=application,
        issue=issue,
        applicant=applicant,
    )


@router.get("/{slug}/comments", response_model=list[IssueCommentResponse])
def list_issue_comments(
    slug: str,
    db: Session = Depends(get_db),
) -> list[IssueCommentResponse]:
    issue_service = IssueService(db)
    issue = issue_service.get_by_slug(slug)
    return comment_tree_response(
        issue=issue,
        rows=issue_service.list_visible_comments(issue),
    )


@router.post(
    "/{slug}/comments",
    response_model=IssueCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_comment(
    slug: str,
    payload: IssueCommentCreate,
    response: Response,
    idempotency_key: str = Header(
        min_length=1,
        max_length=100,
        alias="Idempotency-Key",
    ),
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    rate_limiter: RateLimiter = Depends(get_rate_limiter),
    settings: Settings = Depends(get_settings),
) -> IssueCommentResponse:
    issue_service = IssueService(db, rate_limiter=rate_limiter, settings=settings)
    result = issue_service.create_comment_for_actor(
        slug=slug,
        actor=actor,
        payload=payload,
        idempotency_key=idempotency_key,
    )
    response.headers["Crox-Credits-Mode"] = result.allowance.mode.value
    response.headers["Crox-Credits-Charged-Units"] = str(result.allowance.charged_units)
    response.headers["Crox-Credits-Remaining-Units"] = str(result.allowance.remaining_units)
    response.headers["Crox-Credits-Correlation-Id"] = result.allowance.correlation_id
    response.headers["Crox-Credits-Ledger-Entry-Id"] = result.allowance.ledger_entry_id
    response.headers["Idempotency-Replayed"] = str(result.replayed).lower()
    return comment_response(
        comment=result.comment,
        issue=result.issue,
        author_user_id=actor.user_id,
        author_display_name="You",
        author_role=actor.platform_role,
    )


@router.post(
    "/{slug}/help-applications",
    response_model=IssueHelpApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_help_application(
    slug: str,
    payload: IssueHelpApplicationCreate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> IssueHelpApplicationResponse:
    application, issue, applicant = IssueService(db).create_help_application_for_actor(
        slug=slug,
        actor=actor,
        payload=payload,
    )
    return help_application_response(
        application=application,
        issue=issue,
        applicant=applicant,
    )


@router.post(
    "/{slug}/help-assignments",
    response_model=IssueHelpAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_help_assignment(
    slug: str,
    payload: IssueHelpAssignmentCreate,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
) -> IssueHelpAssignmentResponse:
    assignment, helper = IssueService(db).assign_help_for_actor(
        slug=slug,
        actor=actor,
        payload=payload,
    )
    return help_assignment_response(assignment=assignment, helper=helper)


@router.get("/comments/review-queue", response_model=IssueCommentPageResponse)
def list_issue_comment_review_queue(
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> IssueCommentPageResponse:
    del actor
    items, total = IssueService(db).list_comment_review_queue(
        limit=limit,
        offset=offset,
    )
    return IssueCommentPageResponse(
        items=[
            comment_response(comment=comment, issue=issue, author=author)
            for comment, issue, author in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/comments/{comment_id}/review", response_model=IssueCommentResponse)
def review_issue_comment(
    comment_id: str,
    payload: IssueCommentReview,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
) -> IssueCommentResponse:
    comment, issue, author = IssueService(db).review_comment_for_actor(
        comment_id=comment_id,
        reviewer=actor,
        payload=payload,
    )
    return comment_response(comment=comment, issue=issue, author=author)


@router.delete("/comments/{comment_id}", response_model=IssueCommentResponse)
def delete_issue_comment(
    comment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> IssueCommentResponse:
    comment, issue, author = IssueService(db).delete_comment_for_actor(
        comment_id=comment_id,
        actor=actor,
    )
    return comment_response(comment=comment, issue=issue, author=author)


@router.post("/comments/{comment_id}/support", response_model=IssueCommentResponse)
def support_issue_comment(
    comment_id: str,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> IssueCommentResponse:
    comment, issue, author = IssueService(db).support_comment_for_actor(
        comment_id=comment_id,
        actor=actor,
    )
    return comment_response(comment=comment, issue=issue, author=author)


@router.delete("/comments/{comment_id}/support", response_model=IssueCommentResponse)
def unsupport_issue_comment(
    comment_id: str,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> IssueCommentResponse:
    comment, issue, author = IssueService(db).unsupport_comment_for_actor(
        comment_id=comment_id,
        actor=actor,
    )
    return comment_response(comment=comment, issue=issue, author=author)


@router.post("/evidence/{attachment_id}/support", response_model=IssueEvidenceResponse)
def support_issue_evidence(
    attachment_id: str,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueEvidenceResponse:
    attachment = IssueService(db).support_evidence_for_actor(
        attachment_id=attachment_id,
        actor=actor,
    )
    return evidence_response(attachment=attachment, storage_signer=storage_signer)


@router.delete("/evidence/{attachment_id}/support", response_model=IssueEvidenceResponse)
def unsupport_issue_evidence(
    attachment_id: str,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueEvidenceResponse:
    attachment = IssueService(db).unsupport_evidence_for_actor(
        attachment_id=attachment_id,
        actor=actor,
    )
    return evidence_response(attachment=attachment, storage_signer=storage_signer)


@router.get("/{slug}/engagement", response_model=IssueEngagementResponse)
def get_issue_engagement(
    slug: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
):
    return IssueService(db).get_engagement_for_actor(slug=slug, actor=actor)


@router.get("/{slug}/signals", response_model=IssueSignalSummaryResponse)
def get_issue_signals(
    slug: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> IssueSignalSummaryResponse:
    summary = IssueService(db).get_signals_for_actor(slug=slug, actor=actor)
    issue = summary["issue"]
    return IssueSignalSummaryResponse(
        window_ends_at=summary["window_ends_at"],
        is_window_open=summary["is_window_open"],
        my_signal=signal_response(
            signal=summary["my_signal"],
            issue=issue,
            user_id=actor.user_id,
            user_display_name="You",
        )
        if summary["my_signal"] is not None
        else None,
        counts=summary["counts"],
        recent_signals=[
            signal_response(signal=signal, issue=issue, user=user)
            for signal, user in summary["recent_signals"]
        ],
    )


@router.post(
    "/{slug}/signals",
    response_model=IssueSignalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_signal(
    slug: str,
    payload: IssueSignalCreate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> IssueSignalResponse:
    issue_service = IssueService(db)
    signal = issue_service.create_signal_for_actor(
        slug=slug,
        actor=actor,
        payload=payload,
    )
    issue = issue_service.get_by_slug(slug)
    return signal_response(
        signal=signal,
        issue=issue,
        user_id=actor.user_id,
        user_display_name="You",
    )


@router.get("/{slug}/video-updates", response_model=list[IssueVideoUpdateResponse])
def list_issue_video_updates(
    slug: str,
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> list[IssueVideoUpdateResponse]:
    issue, rows = IssueService(db).list_approved_video_updates_for_issue(slug=slug)
    return [
        video_update_response(
            video_update=video_update,
            issue=issue,
            creator=creator,
            storage_signer=storage_signer,
        )
        for video_update, creator in rows
    ]


@router.post(
    "/{slug}/video-updates/upload-url",
    response_model=IssueVideoUpdateUploadResponse,
)
def create_issue_video_update_upload_url(
    slug: str,
    payload: IssueVideoUpdateUploadCreate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueVideoUpdateUploadResponse:
    presigned, video_update = IssueService(db).create_video_update_upload_url(
        slug=slug,
        actor=actor,
        payload=payload,
        storage_signer=storage_signer,
    )
    return IssueVideoUpdateUploadResponse(
        video_update_id=video_update.id,
        upload_url=presigned.upload_url,
        method=presigned.method,
        headers=presigned.headers,
        storage_key=video_update.raw_object_key or video_update.video_storage_key,
        expires_in_seconds=presigned.expires_in_seconds,
    )


@router.post(
    "/{slug}/video-updates",
    response_model=IssueVideoUpdateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_video_update(
    slug: str,
    payload: IssueVideoUpdateCreate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueVideoUpdateResponse:
    issue_service = IssueService(db)
    video_update = issue_service.create_video_update_for_actor(
        slug=slug,
        actor=actor,
        payload=payload,
    )
    issue = issue_service.get_by_slug(slug)
    return video_update_response(
        video_update=video_update,
        issue=issue,
        creator_user_id=actor.user_id,
        creator_display_name="You",
        storage_signer=storage_signer,
    )


@router.post("/{slug}/watch", response_model=IssueResponse)
def watch_issue(
    slug: str,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
):
    return issue_response(
        issue=IssueService(db).watch_issue_for_actor(slug=slug, actor=actor),
        comment_count=IssueService(db).count_visible_comments(
            IssueService(db).get_by_slug(slug)
        ),
        storage_signer=storage_signer,
    )


@router.delete("/{slug}/watch", response_model=IssueResponse)
def unwatch_issue(
    slug: str,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
):
    return issue_response(
        issue=IssueService(db).unwatch_issue_for_actor(slug=slug, actor=actor),
        comment_count=IssueService(db).count_visible_comments(
            IssueService(db).get_by_slug(slug)
        ),
        storage_signer=storage_signer,
    )


@router.post("/{slug}/affected", response_model=IssueResponse)
def mark_issue_affected(
    slug: str,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
):
    return issue_response(
        issue=IssueService(db).mark_affected_for_actor(slug=slug, actor=actor),
        comment_count=IssueService(db).count_visible_comments(
            IssueService(db).get_by_slug(slug)
        ),
        storage_signer=storage_signer,
    )


@router.delete("/{slug}/affected", response_model=IssueResponse)
def unmark_issue_affected(
    slug: str,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
):
    return issue_response(
        issue=IssueService(db).unmark_affected_for_actor(slug=slug, actor=actor),
        comment_count=IssueService(db).count_visible_comments(
            IssueService(db).get_by_slug(slug)
        ),
        storage_signer=storage_signer,
    )


def issue_response(
    *,
    issue: Issue,
    creator: User | None = None,
    evidence: list[IssueRequestAttachment] | None = None,
    comments: list[tuple] | None = None,
    comment_count: int = 0,
    challenges: list[tuple] | None = None,
    challenge_count: int = 0,
    help_assignments: list[tuple] | None = None,
    activity: list[dict[str, object]] | None = None,
    storage_signer: StorageSigner,
) -> IssueResponse:
    response = IssueResponse.model_validate(issue)
    response.creator_display_name = creator_display_name(
        issue=issue,
        creator=creator,
    )
    response.creator_handle = creator_handle(issue=issue, creator=creator)
    response.creator_avatar_url = creator_avatar_url(issue=issue, creator=creator)
    response.creator_profile_is_public = bool(
        issue.show_creator_name
        and creator
        and issue.creator_identity_policy == IssueCreatorIdentityPolicy.SHOW_CREATOR
    )
    response.evidence_files = [
        evidence_response(attachment=attachment, storage_signer=storage_signer)
        for attachment in evidence or []
    ]
    response.evidence_count = len(response.evidence_files)
    response.comment_count = comment_count
    response.comments = comment_tree_response(issue=issue, rows=comments or [])
    response.challenge_count = challenge_count
    response.challenges = [
        challenge_response(challenge=challenge, issue=issue, challenger=challenger)
        for challenge, challenger in challenges or []
    ]
    response.help_assignments = [
        help_assignment_response(assignment=assignment, helper=helper)
        for assignment, helper in help_assignments or []
    ]
    response.activity_items = [
        IssueActivityResponse.model_validate(item) for item in activity or []
    ]
    if issue.primary_image_storage_key is None:
        return response
    try:
        response.primary_image_url = storage_signer.create_download_url(
            storage_key=issue.primary_image_storage_key,
            expires_in_seconds=900,
        )
    except StorageConfigurationError:
        response.primary_image_url = None
    return response


def creator_display_name(*, issue: Issue, creator: User | None) -> str:
    if (
        not issue.show_creator_name
        or creator is None
        or issue.creator_identity_policy != IssueCreatorIdentityPolicy.SHOW_CREATOR
    ):
        return "Crox user"
    return public_user_display_name(creator)


def creator_handle(*, issue: Issue, creator: User | None) -> str:
    if (
        not issue.show_creator_name
        or creator is None
        or issue.creator_identity_policy != IssueCreatorIdentityPolicy.SHOW_CREATOR
    ):
        return "profile"
    return creator.username or f"user-{creator.id[:8]}"


def creator_avatar_url(*, issue: Issue, creator: User | None) -> str | None:
    if (
        not issue.show_creator_name
        or creator is None
        or issue.creator_identity_policy != IssueCreatorIdentityPolicy.SHOW_CREATOR
    ):
        return None
    return creator.avatar_url


def challenge_response(
    *,
    challenge,
    issue: Issue,
    challenger=None,
    challenger_user_id: str | None = None,
    challenger_display_name: str | None = None,
) -> IssueChallengeResponse:
    user_id = challenger_user_id or getattr(
        challenger,
        "id",
        challenge.challenger_user_id,
    )
    display_name = challenger_display_name or public_user_display_name(challenger)
    handle = getattr(challenger, "username", None) or f"user-{user_id[:8]}"
    return IssueChallengeResponse(
        id=challenge.id,
        issue_id=issue.id,
        issue_slug=issue.slug,
        issue_title=issue.title,
        challenger_user_id=user_id,
        challenger_display_name=display_name,
        challenger_handle=handle,
        reason=challenge.reason,
        details=challenge.details,
        evidence_note=challenge.evidence_note,
        status=challenge.status,
        reviewed_by_user_id=challenge.reviewed_by_user_id,
        review_reason=challenge.review_reason,
        reviewed_at=challenge.reviewed_at,
        created_at=challenge.created_at,
        updated_at=challenge.updated_at,
    )


def help_application_response(
    *,
    application,
    issue: Issue,
    applicant: User,
) -> IssueHelpApplicationResponse:
    return IssueHelpApplicationResponse(
        id=application.id,
        issue_id=issue.id,
        issue_slug=issue.slug,
        issue_title=issue.title,
        applicant_user_id=applicant.id,
        applicant_display_name=public_user_display_name(applicant),
        applicant_handle=applicant.username or f"user-{applicant.id[:8]}",
        help_type=application.help_type,
        note=application.note,
        credential_note=application.credential_note,
        status=application.status,
        reviewed_by_user_id=application.reviewed_by_user_id,
        review_reason=application.review_reason,
        reviewed_at=application.reviewed_at,
        created_at=application.created_at,
        updated_at=application.updated_at,
    )


def help_assignment_response(
    *,
    assignment,
    helper: User,
) -> IssueHelpAssignmentResponse:
    return IssueHelpAssignmentResponse(
        help_type=assignment.help_type,
        user_id=helper.id,
        display_name=public_user_display_name(helper),
        handle=helper.username or f"user-{helper.id[:8]}",
        status=assignment.status,
    )


def comment_tree_response(*, issue: Issue, rows: list[tuple]) -> list[IssueCommentResponse]:
    responses = [
        comment_response(comment=comment, issue=issue, author=author)
        for comment, author in rows
    ]
    by_id = {comment.id: comment for comment in responses}
    roots: list[IssueCommentResponse] = []
    for comment in responses:
        if comment.parent_comment_id and comment.parent_comment_id in by_id:
            by_id[comment.parent_comment_id].replies.append(comment)
        else:
            roots.append(comment)
    return roots


def comment_response(
    *,
    comment,
    issue: Issue,
    author=None,
    author_user_id: str | None = None,
    author_display_name: str | None = None,
    author_role: str | None = None,
) -> IssueCommentResponse:
    is_deleted = comment.status == IssueCommentStatus.DELETED
    display_name = (
        "Crox user"
        if is_deleted
        else author_display_name or public_user_display_name(author)
    )
    user_id = author_user_id or getattr(author, "id", comment.author_user_id)
    role = "normal_user" if is_deleted else author_role or str(getattr(author, "platform_role", "normal_user"))
    handle = getattr(author, "username", None) or f"user-{user_id[:8]}"
    return IssueCommentResponse(
        id=comment.id,
        issue_id=issue.id,
        issue_slug=issue.slug,
        issue_title=issue.title,
        author_user_id=user_id,
        author_display_name=display_name,
        author_handle=handle,
        author_avatar_url=getattr(author, "avatar_url", None),
        author_role=role,
        parent_comment_id=comment.parent_comment_id,
        body="This comment was deleted." if is_deleted else comment.body,
        status=comment.status,
        support_count=0 if is_deleted else comment.support_count,
        review_reason=comment.review_reason,
        created_at=comment.created_at,
        updated_at=comment.updated_at,
    )


def signal_response(
    *,
    signal: IssueSignal,
    issue: Issue,
    user: User | None = None,
    user_id: str | None = None,
    user_display_name: str | None = None,
) -> IssueSignalResponse:
    signal_user_id = user_id or getattr(user, "id", signal.user_id)
    user_is_public = (
        user is not None
        and getattr(user, "profile_visibility", ProfileVisibility.PUBLIC)
        == ProfileVisibility.PUBLIC
    )
    handle = getattr(user, "username", None) or f"user-{signal_user_id[:8]}"
    return IssueSignalResponse(
        id=signal.id,
        issue_id=issue.id,
        issue_slug=issue.slug,
        signal_type=signal.signal_type,
        message=signal.message,
        user_id=signal_user_id,
        user_display_name=user_display_name or public_user_display_name(user),
        user_handle=handle if user_is_public else None,
        user_avatar_url=getattr(user, "avatar_url", None) if user_is_public else None,
        created_at=signal.created_at,
        updated_at=signal.updated_at,
    )


def video_update_response(
    *,
    video_update: IssueVideoUpdate,
    issue: Issue,
    creator: User | None = None,
    creator_user_id: str | None = None,
    creator_display_name: str | None = None,
    storage_signer: StorageSigner,
    report_count: int = 0,
) -> IssueVideoUpdateResponse:
    user_id = creator_user_id or getattr(
        creator,
        "id",
        video_update.creator_user_id,
    )
    creator_is_public = (
        creator is not None
        and getattr(creator, "profile_visibility", ProfileVisibility.PUBLIC)
        == ProfileVisibility.PUBLIC
    )
    public_statuses = {
        IssueVideoUpdateStatus.APPROVED,
        IssueVideoUpdateStatus.PUBLISHED,
    }
    playback_storage_key = (
        video_update.processed_object_key or video_update.video_storage_key
    )
    if video_update.status in public_statuses and video_update.cdn_url:
        video_url = video_update.cdn_url
    elif video_update.status in public_statuses:
        try:
            video_url = storage_signer.create_download_url(
                storage_key=playback_storage_key,
                expires_in_seconds=900,
            )
        except StorageConfigurationError:
            video_url = None
    else:
        video_url = None
    return IssueVideoUpdateResponse(
        id=video_update.id,
        issue_id=issue.id,
        issue_slug=issue.slug,
        issue_title=issue.title,
        issue_location=issue.location,
        issue_topic=issue.topic,
        creator_user_id=user_id,
        creator_display_name=creator_display_name or public_user_display_name(creator),
        creator_handle=(
            (getattr(creator, "username", None) or f"user-{user_id[:8]}")
            if creator_is_public
            else None
        ),
        creator_avatar_url=(
            getattr(creator, "avatar_url", None) if creator_is_public else None
        ),
        title=video_update.title,
        caption=video_update.caption,
        video_file_name=video_update.video_file_name,
        video_content_type=video_update.video_content_type,
        video_size_bytes=video_update.video_size_bytes,
        raw_object_key=video_update.raw_object_key,
        processed_object_key=video_update.processed_object_key,
        thumbnail_object_key=video_update.thumbnail_object_key,
        safety_frame_object_keys=video_update.safety_frame_object_keys or [],
        cdn_url=video_update.cdn_url,
        source_size_bytes=video_update.source_size_bytes,
        processed_size_bytes=video_update.processed_size_bytes,
        video_width=video_update.video_width,
        video_height=video_update.video_height,
        duration_seconds=video_update.duration_seconds,
        video_url=video_url,
        status=video_update.status,
        moderation_status=video_update.moderation_status,
        moderation_reason=video_update.moderation_reason,
        processing_error=video_update.processing_error,
        review_reason=video_update.review_reason,
        published_at=video_update.published_at,
        report_count=report_count,
        report_escalated_at=video_update.report_escalated_at,
        report_escalation_reason=video_update.report_escalation_reason,
        report_escalation_count=video_update.report_escalation_count,
        created_at=video_update.created_at,
        updated_at=video_update.updated_at,
    )


def content_report_item_response(
    item: dict[str, object],
    *,
    storage_signer: StorageSigner,
) -> IssueContentReportResponse:
    reporter_display_name = (
        item.get("reporter_display_name")
        or item.get("reporter_username")
        or item.get("reporter_email")
        or "Crox user"
    )
    safety_frame_object_keys = _string_list(item.get("safety_frame_object_keys"))
    return IssueContentReportResponse(
        id=str(item["id"]),
        target_type=str(item["target_type"]),
        target_id=str(item["target_id"]),
        issue_id=str(item["issue_id"]),
        issue_slug=str(item["issue_slug"]),
        issue_title=str(item["issue_title"]),
        target_title=str(item["target_title"]),
        target_excerpt=str(item.get("target_excerpt") or ""),
        target_status=str(item["target_status"]),
        safety_frame_object_keys=safety_frame_object_keys,
        safety_frame_urls=_signed_safety_frame_urls(
            safety_frame_object_keys,
            storage_signer=storage_signer,
        ),
        reporter_user_id=str(item["reporter_user_id"]),
        reporter_display_name=str(reporter_display_name),
        reporter_email=item.get("reporter_email"),
        reason=item["reason"],
        message=item.get("message"),
        status=item["status"],
        created_at=item["created_at"],
        updated_at=item["updated_at"],
        reviewed_by_user_id=item.get("reviewed_by_user_id"),
        review_reason=item.get("review_reason"),
        reviewed_at=item.get("reviewed_at"),
    )


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _signed_safety_frame_urls(
    storage_keys: list[str],
    *,
    storage_signer: StorageSigner,
) -> list[str]:
    urls: list[str] = []
    for storage_key in storage_keys:
        try:
            urls.append(
                storage_signer.create_download_url(
                    storage_key=storage_key,
                    expires_in_seconds=900,
                )
            )
        except StorageConfigurationError:
            return []
    return urls


def video_update_report_response(
    *,
    report: IssueVideoUpdateReport,
    video_update: IssueVideoUpdate,
    issue: Issue,
    reporter: User | None,
) -> IssueVideoUpdateReportResponse:
    reporter_is_public = (
        reporter is not None
        and getattr(reporter, "profile_visibility", ProfileVisibility.PUBLIC)
        == ProfileVisibility.PUBLIC
    )
    return IssueVideoUpdateReportResponse(
        id=report.id,
        video_update_id=video_update.id,
        issue_id=issue.id,
        issue_slug=issue.slug,
        issue_title=issue.title,
        reporter_user_id=report.reporter_user_id,
        reporter_display_name=(
            public_user_display_name(reporter) if reporter_is_public else "Crox user"
        ),
        reason=report.reason,
        message=report.message,
        created_at=report.created_at,
        updated_at=report.updated_at,
    )


def issue_report_response(
    *,
    report: IssueReport,
    issue: Issue,
    reporter: User | None,
) -> IssueReportResponse:
    reporter_is_public = (
        reporter is not None
        and getattr(reporter, "profile_visibility", ProfileVisibility.PUBLIC)
        == ProfileVisibility.PUBLIC
    )
    return IssueReportResponse(
        id=report.id,
        issue_id=issue.id,
        issue_slug=issue.slug,
        issue_title=issue.title,
        reporter_user_id=report.reporter_user_id,
        reporter_display_name=(
            public_user_display_name(reporter) if reporter_is_public else "Crox user"
        ),
        reason=report.reason,
        message=report.message,
        created_at=report.created_at,
        updated_at=report.updated_at,
    )


def comment_report_response(
    *,
    report: IssueCommentReport,
    comment,
    issue: Issue,
    reporter: User | None,
) -> IssueCommentReportResponse:
    reporter_is_public = (
        reporter is not None
        and getattr(reporter, "profile_visibility", ProfileVisibility.PUBLIC)
        == ProfileVisibility.PUBLIC
    )
    return IssueCommentReportResponse(
        id=report.id,
        comment_id=comment.id,
        issue_id=issue.id,
        issue_slug=issue.slug,
        issue_title=issue.title,
        reporter_user_id=report.reporter_user_id,
        reporter_display_name=(
            public_user_display_name(reporter) if reporter_is_public else "Crox user"
        ),
        reason=report.reason,
        message=report.message,
        created_at=report.created_at,
        updated_at=report.updated_at,
    )


def public_user_display_name(user: User | None) -> str:
    if user is None:
        return "Crox user"
    if user.profile_visibility != ProfileVisibility.PUBLIC:
        return "Crox user"
    public_handle = user.username or f"user-{user.id[:8]}"
    if user.show_display_name_on_profile and user.display_name:
        return user.display_name
    return public_handle


def evidence_response(
    *,
    attachment: IssueRequestAttachment,
    storage_signer: StorageSigner,
) -> IssueEvidenceResponse:
    try:
        url = storage_signer.create_download_url(
            storage_key=attachment.storage_key,
            expires_in_seconds=900,
        )
    except StorageConfigurationError:
        url = None
    return IssueEvidenceResponse(
        id=attachment.id,
        attachment_type=attachment.attachment_type,
        file_name=attachment.file_name,
        content_type=attachment.content_type,
        size_bytes=attachment.size_bytes,
        support_count=attachment.support_count,
        url=url,
        created_at=attachment.created_at,
    )
