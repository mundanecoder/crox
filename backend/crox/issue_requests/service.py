from datetime import UTC, datetime
from pathlib import PurePosixPath
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from crox.audit_logs.repository import AuditLogRepository
from crox.authz.context import ActorContext
from crox.authz import checker
from crox.authz.features import AuthzAction, AuthzFeature
from crox.duplicates.bloom import (
    IssueDuplicateInput,
    build_issue_bloom_filter,
    is_possible_duplicate,
)
from crox.issue_requests.evidence_transitions import (
    EvidenceTransitionCommand,
    EvidenceTransitionContext,
    EvidenceTransitionError,
    apply_evidence_transition,
)
from crox.issue_requests.evidence_policy import allowed_evidence_actions
from crox.issue_requests.models import (
    DuplicateCheckStatus,
    IssueClipPolicy,
    IssueCommentPolicy,
    IssueCreatorIdentityPolicy,
    IssueEvidencePolicy,
    IssueOwnershipMode,
    IssueRequest,
    IssueRequestAttachmentEventType,
    IssueRequestAttachmentVisibility,
    IssueRequestEvidenceType,
    IssueRequestRetentionStatus,
    IssueRequestAttachmentStatus,
    IssueRequestStatus,
    IssueRequestTombstoneReason,
    RoomType,
)
from crox.issue_requests.repository import IssueRequestRepository
from crox.issue_requests.schemas import (
    IssueRequestAssignment,
    IssueRequestAttachmentCreate,
    IssueRequestAttachmentForceRemove,
    IssueRequestAttachmentHide,
    IssueRequestAttachmentModeratorResponse,
    IssueRequestAttachmentRemovalApproval,
    IssueRequestAttachmentRemovalDenial,
    IssueRequestAttachmentRemovalRequest,
    IssueRequestAttachmentReplacementCreate,
    IssueRequestAttachmentRequesterResponse,
    IssueRequestAttachmentRestore,
    IssueRequestAttachmentReview,
    IssueRequestAttachmentUpdate,
    IssueRequestAttachmentUploadCreate,
    IssueRequestCreate,
    IssueRequestReview,
    IssueRequestUpdate,
)
from crox.issues.service import IssueService
from crox.moderators.models import ModeratorAction
from crox.moderators.repository import ModeratorRepository
from crox.notifications.service import NotificationService
from crox.storage import StorageConfigurationError, StorageSigner
from crox.users.models import PlatformRole
from crox.users.repository import UserRepository


class IssueRequestService:
    def __init__(self, db: Session) -> None:
        self._repository = IssueRequestRepository(db)

    def create_for_actor(self, actor: ActorContext, payload: IssueRequestCreate):
        self._ensure_actor_can_create_for_scope(actor=actor, payload=payload)
        room_policy = _room_policy_for_payload(payload)
        duplicate_filter_bits = build_issue_bloom_filter(
            IssueDuplicateInput(
                title=payload.title,
                description=" ".join(
                    [
                        payload.short_summary or "",
                        payload.room_type,
                        payload.room_intent,
                        payload.description,
                        payload.why_now or "",
                        payload.public_interest_reason or "",
                        payload.affected_scope or "",
                        payload.impact_started_at or "",
                        " ".join(payload.affected_groups),
                        " ".join(payload.responsible_parties),
                        " ".join(payload.desired_outcomes),
                    ]
                ),
                topic=payload.topic,
                scope=payload.scope,
                location=payload.location,
                latitude=payload.latitude,
                longitude=payload.longitude,
            )
        )
        possible_duplicate_issue_request_id = (
            self._find_possible_duplicate_issue_request_id(
                payload=payload,
                duplicate_filter_bits=duplicate_filter_bits,
            )
        )
        duplicate_check_status = (
            DuplicateCheckStatus.POSSIBLE_DUPLICATE
            if possible_duplicate_issue_request_id
            else DuplicateCheckStatus.CLEAR
        )

        issue_request = self._repository.create(
            creator_user_id=actor.user_id,
            title=payload.title,
            description=payload.description,
            topic=payload.topic,
            room_type=payload.room_type,
            room_intent=payload.room_intent,
            issue_type=payload.issue_type,
            short_summary=payload.short_summary,
            urgency_level=payload.urgency_level,
            why_now=payload.why_now,
            public_interest_reason=payload.public_interest_reason,
            ownership_mode=payload.ownership_mode,
            comments_policy=room_policy["comments_policy"],
            evidence_policy=room_policy["evidence_policy"],
            clips_policy=room_policy["clips_policy"],
            creator_identity_policy=room_policy["creator_identity_policy"],
            affected_groups=payload.affected_groups,
            affected_scope=payload.affected_scope,
            impact_started_at=payload.impact_started_at,
            is_recurring=payload.is_recurring,
            responsible_parties=payload.responsible_parties,
            prior_complaint_reference=payload.prior_complaint_reference,
            official_document_note=payload.official_document_note,
            desired_outcomes=payload.desired_outcomes,
            first_public_action=payload.first_public_action,
            supporting_links=payload.supporting_links,
            scope=payload.scope,
            state=payload.state,
            district=payload.district,
            location=payload.location,
            latitude=payload.latitude,
            longitude=payload.longitude,
            evidence_note=payload.evidence_note,
            show_creator_name=payload.show_creator_name,
            requested_help_types=payload.requested_help_types,
            duplicate_check_status=duplicate_check_status,
            duplicate_filter_bits=duplicate_filter_bits,
            possible_duplicate_issue_request_id=possible_duplicate_issue_request_id,
        )
        if self._should_auto_approve_on_create(
            actor=actor,
            duplicate_check_status=duplicate_check_status,
        ):
            issue_request.status = IssueRequestStatus.APPROVED
            issue_request.reviewed_by_user_id = actor.user_id
            issue_request.review_reason = "Auto-approved by issue creation policy."
            issue_request.reviewed_at = datetime.now(UTC)
            issue_request.approved_help_types = []
            issue_request = self._repository.save(issue_request)
            IssueService(self._repository.db).publish_from_issue_request(
                issue_request=issue_request,
                reviewer=actor,
            )
            NotificationService(self._repository.db).notify_issue_request_reviewed(
                issue_request=issue_request,
            )
            return issue_request
        NotificationService(self._repository.db).notify_issue_request_submitted(
            issue_request=issue_request,
        )
        return issue_request

    def list_for_actor(self, actor: ActorContext):
        return self._repository.list_by_creator(actor.user_id)

    def delete_for_actor(self, *, issue_request_id: str, actor: ActorContext) -> None:
        issue_request = self._repository.get_by_id(issue_request_id)
        if issue_request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue request not found.",
            )
        if (
            IssueRequestRetentionStatus(issue_request.retention_status)
            != IssueRequestRetentionStatus.ACTIVE
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue request not found.",
            )

        actor_role = PlatformRole(actor.platform_role)
        is_owner = issue_request.creator_user_id == actor.user_id
        is_admin = actor_role in {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}
        if not is_owner and not is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot delete this issue request.",
            )

        if (
            issue_request.status == IssueRequestStatus.APPROVED
            or self._repository.has_linked_public_issue(issue_request.id)
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Approved public issue requests cannot be deleted from this "
                    "request flow. Archive the public issue room first."
                ),
            )

        creator_user_id = issue_request.creator_user_id
        tombstone_reason = (
            IssueRequestTombstoneReason.REQUESTER_DELETED
            if is_owner
            else IssueRequestTombstoneReason.ADMIN_REMOVED
        )
        previous_retention_status = IssueRequestRetentionStatus(
            issue_request.retention_status
        )
        tombstoned_at = datetime.now(UTC)
        self._repository.tombstone_request(
            issue_request=issue_request,
            actor_user_id=actor.user_id,
            actor_role=actor_role.value,
            reason=tombstone_reason,
            tombstoned_at=tombstoned_at,
        )
        AuditLogRepository(self._repository.db).record(
            event_type="issue_request.tombstoned",
            actor_user_id=actor.user_id,
            target_user_id=creator_user_id,
            metadata_json={
                "issue_request_id": issue_request_id,
                "actor_platform_role": actor_role.value,
                "previous_retention_status": previous_retention_status.value,
                "new_retention_status": IssueRequestRetentionStatus.TOMBSTONED.value,
                "request_status": IssueRequestStatus(issue_request.status).value,
                "tombstone_reason": tombstone_reason.value,
            },
        )

    def update_for_actor(
        self,
        *,
        issue_request_id: str,
        actor: ActorContext,
        payload: IssueRequestUpdate,
    ):
        issue_request = self._require_creator(
            issue_request_id,
            actor,
            forbidden_detail="You cannot edit this issue request.",
        )

        duplicate_filter_bits = build_issue_bloom_filter(
            IssueDuplicateInput(
                title=payload.title,
                description=" ".join(
                    [
                        payload.short_summary or "",
                        payload.room_type,
                        payload.room_intent,
                        payload.description,
                        payload.why_now or "",
                        payload.public_interest_reason or "",
                        payload.affected_scope or "",
                        payload.impact_started_at or "",
                        " ".join(payload.affected_groups),
                        " ".join(payload.responsible_parties),
                        " ".join(payload.desired_outcomes),
                    ]
                ),
                topic=payload.topic,
                scope=payload.scope,
                location=payload.location,
                latitude=payload.latitude,
                longitude=payload.longitude,
            )
        )
        possible_duplicate_issue_request_id = (
            self._find_possible_duplicate_issue_request_id(
                payload=payload,
                duplicate_filter_bits=duplicate_filter_bits,
                exclude_issue_request_id=issue_request.id,
            )
        )

        duplicate_check_status = (
            DuplicateCheckStatus.POSSIBLE_DUPLICATE
            if possible_duplicate_issue_request_id
            else DuplicateCheckStatus.CLEAR
        )
        self._ensure_actor_can_create_for_scope(actor=actor, payload=payload)
        room_policy = _room_policy_for_payload(payload)

        if issue_request.status == IssueRequestStatus.APPROVED:
            self._set_pending_update(
                issue_request=issue_request,
                payload=payload,
                room_policy=room_policy,
                duplicate_filter_bits=duplicate_filter_bits,
                duplicate_check_status=duplicate_check_status,
                possible_duplicate_issue_request_id=possible_duplicate_issue_request_id,
            )
            return self._repository.save(issue_request)

        self._apply_payload_to_issue_request(
            issue_request=issue_request,
            payload=payload,
            room_policy=room_policy,
            duplicate_filter_bits=duplicate_filter_bits,
            duplicate_check_status=duplicate_check_status,
            possible_duplicate_issue_request_id=possible_duplicate_issue_request_id,
        )
        if issue_request.status in {
            IssueRequestStatus.REJECTED,
            IssueRequestStatus.DUPLICATE_REDIRECTED,
        }:
            issue_request.status = IssueRequestStatus.SUBMITTED
            issue_request.reviewed_by_user_id = None
            issue_request.review_reason = None
            issue_request.reviewed_at = None
            issue_request.assigned_reviewer_user_id = None
            issue_request.duplicate_of_issue_id = None
            issue_request.duplicate_redirected_at = None

        return self._repository.save(issue_request)

    def get_visible_to_actor(self, issue_request_id: str, actor: ActorContext):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        if issue_request.creator_user_id == actor.user_id:
            return issue_request

        can_view_queue = checker.can(
            actor,
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.VIEW_QUEUE,
            self._repository.db,
        )
        if can_view_queue and (
            issue_request.status == IssueRequestStatus.SUBMITTED
            or issue_request.pending_update_created_at is not None
        ):
            if PlatformRole(actor.platform_role) in {
                PlatformRole.MODERATOR,
                PlatformRole.SUPER_MODERATOR,
            }:
                self._ensure_user_can_review_request_scope(
                    user_id=actor.user_id,
                    issue_request=issue_request,
                )
            return issue_request

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot view this issue request.",
        )

    def _get_active_issue_request_or_404(self, issue_request_id: str):
        issue_request = self._repository.get_active_by_id(issue_request_id)
        if issue_request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue request not found.",
            )
        return issue_request

    def create_attachment_upload_url(
        self,
        *,
        issue_request_id: str,
        actor: ActorContext,
        payload: IssueRequestAttachmentUploadCreate,
        storage_signer: StorageSigner,
    ):
        issue_request = self._require_creator(issue_request_id, actor)
        self._require_ordinary_evidence_upload_allowed(issue_request)
        storage_key = self._build_storage_key(
            issue_request_id=issue_request_id,
            file_name=payload.file_name,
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
        return presigned, storage_key

    def create_attachment(
        self,
        *,
        issue_request_id: str,
        actor: ActorContext,
        payload: IssueRequestAttachmentCreate,
    ):
        issue_request = self._require_creator(issue_request_id, actor)
        self._require_ordinary_evidence_upload_allowed(issue_request)
        expected_prefix = f"issue-requests/{issue_request_id}/"
        if not payload.storage_key.startswith(expected_prefix):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Attachment storage key does not match this issue request.",
            )
        attachment = self._repository.create_attachment(
            issue_request_id=issue_request_id,
            uploader_user_id=actor.user_id,
            attachment_type=self._attachment_type_for_content_type(
                payload.content_type
            ),
            file_name=payload.file_name,
            content_type=payload.content_type,
            size_bytes=payload.size_bytes,
            storage_key=payload.storage_key,
            evidence_type=payload.evidence_type,
            actor_role=actor.platform_role,
        )
        if issue_request.status == IssueRequestStatus.APPROVED:
            self._ensure_pending_update_from_current(issue_request)
            self._repository.save(issue_request)
        return attachment

    def replace_rejected_attachment_for_actor(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
        payload: IssueRequestAttachmentReplacementCreate,
    ):
        issue_request = self._require_creator(issue_request_id, actor)
        self._require_rejected_evidence_replacement_allowed(issue_request)
        if issue_request.status not in {
            IssueRequestStatus.SUBMITTED,
            IssueRequestStatus.APPROVED,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Rejected evidence can only be replaced on open or approved requests.",
            )

        parent = self._repository.get_attachment_by_id_for_update(attachment_id)
        if parent is None or parent.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        if parent.uploader_user_id != actor.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot replace this evidence.",
            )
        if (
            IssueRequestAttachmentStatus(parent.status)
            != IssueRequestAttachmentStatus.REJECTED
            or IssueRequestAttachmentVisibility(parent.visibility)
            != IssueRequestAttachmentVisibility.PRIVATE
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only rejected private evidence can be replaced.",
            )

        expected_prefix = f"issue-requests/{issue_request_id}/"
        if not payload.storage_key.startswith(expected_prefix):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Attachment storage key does not match this issue request.",
            )
        if payload.storage_key == parent.storage_key:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Replacement evidence must use a new storage key.",
            )

        attachment = self._repository.create_attachment(
            issue_request_id=issue_request_id,
            uploader_user_id=actor.user_id,
            attachment_type=self._attachment_type_for_content_type(
                payload.content_type
            ),
            file_name=payload.file_name,
            content_type=payload.content_type,
            size_bytes=payload.size_bytes,
            storage_key=payload.storage_key,
            evidence_type=payload.evidence_type,
            actor_role=actor.platform_role,
            replaces_evidence_id=parent.id,
            event_type=IssueRequestAttachmentEventType.EVIDENCE_REPLACEMENT_CREATED,
            event_metadata={"replaces_evidence_id": parent.id},
        )
        if issue_request.status == IssueRequestStatus.APPROVED:
            self._ensure_pending_update_from_current(issue_request)
            self._repository.save(issue_request)
        return attachment

    def upload_attachment(
        self,
        *,
        issue_request_id: str,
        actor: ActorContext,
        file_name: str,
        content_type: str,
        body: bytes,
        storage_signer: StorageSigner,
    ):
        issue_request = self._require_creator(issue_request_id, actor)
        self._require_ordinary_evidence_upload_allowed(issue_request)
        if not file_name.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="File name is required.",
            )
        if not content_type.strip():
            content_type = "application/octet-stream"
        if not body:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Attachment file is empty.",
            )
        if len(body) > 100 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Attachment file must be 100 MB or smaller.",
            )

        storage_key = self._build_storage_key(
            issue_request_id=issue_request.id,
            file_name=file_name,
        )
        try:
            storage_signer.upload_object(
                storage_key=storage_key,
                content_type=content_type,
                body=body,
            )
        except StorageConfigurationError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

        attachment = self._repository.create_attachment(
            issue_request_id=issue_request.id,
            uploader_user_id=actor.user_id,
            attachment_type=self._attachment_type_for_content_type(content_type),
            file_name=file_name,
            content_type=content_type,
            size_bytes=len(body),
            storage_key=storage_key,
            actor_role=actor.platform_role,
        )
        if issue_request.status == IssueRequestStatus.APPROVED:
            self._ensure_pending_update_from_current(issue_request)
            self._repository.save(issue_request)
        return attachment

    def list_attachments_visible_to_actor(
        self,
        *,
        issue_request_id: str,
        actor: ActorContext,
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        self._ensure_actor_can_view_attachment_metadata(
            actor=actor,
            issue_request=issue_request,
        )
        return self._repository.list_attachments(issue_request_id)

    def list_attachment_responses_visible_to_actor(
        self,
        *,
        issue_request_id: str,
        actor: ActorContext,
    ) -> list[IssueRequestAttachmentRequesterResponse]:
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        self._ensure_actor_can_view_attachment_metadata(
            actor=actor,
            issue_request=issue_request,
        )
        return [
            self._requester_attachment_response(
                issue_request=issue_request,
                attachment=attachment,
                actor=actor,
            )
            for attachment in self._repository.list_attachments(issue_request_id)
        ]

    def attachment_requester_response_for_actor(
        self,
        *,
        issue_request_id: str,
        attachment,
        actor: ActorContext,
    ) -> IssueRequestAttachmentRequesterResponse:
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        if attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        return self._requester_attachment_response(
            issue_request=issue_request,
            attachment=attachment,
            actor=actor,
        )

    def attachment_moderator_response_for_actor(
        self,
        *,
        issue_request_id: str,
        attachment,
        actor: ActorContext,
    ) -> IssueRequestAttachmentModeratorResponse:
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        if attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        return self._moderator_attachment_response(
            issue_request=issue_request,
            attachment=attachment,
            actor=actor,
        )

    def create_attachment_download_url(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
        storage_signer: StorageSigner,
    ):
        issue_request = self.get_visible_to_actor(issue_request_id, actor)
        attachment = self._repository.get_attachment_by_id(attachment_id)
        if attachment is None or attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        if (
            IssueRequestAttachmentStatus(attachment.status)
            == IssueRequestAttachmentStatus.CANCELLED
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        self._ensure_actor_can_download_attachment(
            actor=actor,
            issue_request=issue_request,
            attachment=attachment,
        )
        try:
            return storage_signer.create_download_url(
                storage_key=attachment.storage_key,
                expires_in_seconds=900,
            )
        except StorageConfigurationError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

    def update_attachment_for_actor(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
        payload: IssueRequestAttachmentUpdate,
    ):
        attachment = self._require_owned_pending_private_attachment(
            issue_request_id=issue_request_id,
            attachment_id=attachment_id,
            actor=actor,
            action_name="edit",
        )
        return self._repository.update_pending_attachment_evidence_type(
            attachment=attachment,
            evidence_type=IssueRequestEvidenceType(payload.evidence_type),
            actor_user_id=actor.user_id,
            actor_role=actor.platform_role,
        )

    def cancel_attachment_for_actor(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
    ) -> None:
        attachment = self._require_owned_pending_private_attachment(
            issue_request_id=issue_request_id,
            attachment_id=attachment_id,
            actor=actor,
            action_name="delete",
        )
        self._repository.cancel_pending_attachment(
            attachment=attachment,
            actor_user_id=actor.user_id,
            actor_role=actor.platform_role,
        )

    def request_attachment_removal_for_actor(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
        payload: IssueRequestAttachmentRemovalRequest,
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        self._require_evidence_removal_request_allowed(issue_request)

        attachment = self._repository.get_attachment_by_id_for_update(attachment_id)
        if attachment is None or attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        if attachment.uploader_user_id != actor.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot request removal for this evidence.",
            )
        if (
            IssueRequestAttachmentStatus(attachment.status)
            != IssueRequestAttachmentStatus.APPROVED
            or IssueRequestAttachmentVisibility(attachment.visibility)
            != IssueRequestAttachmentVisibility.PUBLIC
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only approved public evidence can be requested for removal.",
            )

        try:
            apply_evidence_transition(
                attachment=attachment,
                command=EvidenceTransitionCommand.REQUEST_REMOVAL,
                context=EvidenceTransitionContext(
                    actor_id=actor.user_id,
                    actor_role=actor.platform_role,
                    reason_code=payload.reason_code,
                    public_reason=payload.public_reason,
                ),
                record_event=self._repository.record_attachment_event,
            )
        except EvidenceTransitionError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc
        return self._repository.save_attachment(attachment)

    def deny_attachment_removal_for_moderation(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
        payload: IssueRequestAttachmentRemovalDenial,
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)

        attachment = self._repository.get_attachment_by_id_for_update(attachment_id)
        if attachment is None or attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        self._ensure_actor_can_resolve_evidence_removal(
            actor=actor,
            issue_request=issue_request,
        )

        if (
            IssueRequestAttachmentStatus(attachment.status)
            != IssueRequestAttachmentStatus.REMOVAL_REQUESTED
            or IssueRequestAttachmentVisibility(attachment.visibility)
            not in {
                IssueRequestAttachmentVisibility.PUBLIC,
                IssueRequestAttachmentVisibility.HIDDEN,
            }
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only evidence with a pending removal request can be denied.",
            )

        try:
            apply_evidence_transition(
                attachment=attachment,
                command=EvidenceTransitionCommand.DENY_REMOVAL,
                context=EvidenceTransitionContext(
                    actor_id=actor.user_id,
                    actor_role=actor.platform_role,
                    public_reason=payload.public_reason,
                ),
                record_event=self._repository.record_attachment_event,
            )
        except EvidenceTransitionError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc
        return self._repository.save_attachment(attachment)

    def approve_attachment_removal_for_moderation(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
        payload: IssueRequestAttachmentRemovalApproval,
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)

        attachment = self._repository.get_attachment_by_id_for_update(attachment_id)
        if attachment is None or attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        self._ensure_actor_can_resolve_evidence_removal(
            actor=actor,
            issue_request=issue_request,
        )

        if (
            IssueRequestAttachmentStatus(attachment.status)
            != IssueRequestAttachmentStatus.REMOVAL_REQUESTED
            or IssueRequestAttachmentVisibility(attachment.visibility)
            not in {
                IssueRequestAttachmentVisibility.PUBLIC,
                IssueRequestAttachmentVisibility.HIDDEN,
            }
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only evidence with a pending removal request can be approved.",
            )

        try:
            apply_evidence_transition(
                attachment=attachment,
                command=EvidenceTransitionCommand.APPROVE_REMOVAL,
                context=EvidenceTransitionContext(
                    actor_id=actor.user_id,
                    actor_role=actor.platform_role,
                    reason_code=payload.reason_code,
                    public_reason=payload.public_reason,
                ),
                record_event=self._repository.record_attachment_event,
            )
        except EvidenceTransitionError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc

        saved_attachment = self._repository.save_attachment(attachment)
        if issue_request.status == IssueRequestStatus.APPROVED:
            IssueService(self._repository.db).sync_from_issue_request(
                issue_request=issue_request,
            )
        return saved_attachment

    def restore_hidden_attachment_for_moderation(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
        payload: IssueRequestAttachmentRestore,
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)

        attachment = self._repository.get_attachment_by_id_for_update(attachment_id)
        if attachment is None or attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        self._ensure_actor_can_resolve_evidence_removal(
            actor=actor,
            issue_request=issue_request,
        )

        if (
            IssueRequestAttachmentStatus(attachment.status)
            != IssueRequestAttachmentStatus.HIDDEN
            or IssueRequestAttachmentVisibility(attachment.visibility)
            != IssueRequestAttachmentVisibility.HIDDEN
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only hidden evidence can be restored.",
            )
        if not self._hidden_state_is_public_visibility_suppression(
            attachment_id=attachment.id
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Only approved evidence hidden for public visibility suppression "
                    "can be restored."
                ),
            )

        try:
            apply_evidence_transition(
                attachment=attachment,
                command=EvidenceTransitionCommand.RESTORE,
                context=EvidenceTransitionContext(
                    actor_id=actor.user_id,
                    actor_role=actor.platform_role,
                    internal_reason=payload.internal_reason,
                    public_reason=payload.public_reason,
                ),
                record_event=self._repository.record_attachment_event,
            )
        except EvidenceTransitionError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc

        saved_attachment = self._repository.save_attachment(attachment)
        if issue_request.status == IssueRequestStatus.APPROVED:
            IssueService(self._repository.db).sync_from_issue_request(
                issue_request=issue_request,
            )
        return saved_attachment

    def force_remove_attachment_for_admin(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
        payload: IssueRequestAttachmentForceRemove,
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)

        attachment = self._repository.get_attachment_by_id_for_update(attachment_id)
        if attachment is None or attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        self._ensure_actor_can_force_remove_evidence(actor=actor)

        if not _attachment_can_be_force_removed(attachment):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only active public or hidden evidence can be force removed.",
            )

        try:
            apply_evidence_transition(
                attachment=attachment,
                command=EvidenceTransitionCommand.FORCE_REMOVE,
                context=EvidenceTransitionContext(
                    actor_id=actor.user_id,
                    actor_role=actor.platform_role,
                    reason_code=payload.reason_code,
                    internal_reason=payload.internal_reason,
                    public_reason=payload.public_reason,
                ),
                record_event=self._repository.record_attachment_event,
            )
        except EvidenceTransitionError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc

        saved_attachment = self._repository.save_attachment(attachment)
        if issue_request.status == IssueRequestStatus.APPROVED:
            IssueService(self._repository.db).sync_from_issue_request(
                issue_request=issue_request,
            )
        return saved_attachment

    def _hidden_state_is_public_visibility_suppression(
        self,
        *,
        attachment_id: str,
    ) -> bool:
        events = self._repository.list_attachment_events(attachment_id=attachment_id)
        if not events:
            return False

        latest_event = events[-1]
        return (
            latest_event.event_type
            == IssueRequestAttachmentEventType.EVIDENCE_HIDDEN
            and latest_event.from_status == IssueRequestAttachmentStatus.APPROVED
            and latest_event.to_status == IssueRequestAttachmentStatus.HIDDEN
            and latest_event.from_visibility == IssueRequestAttachmentVisibility.PUBLIC
            and latest_event.to_visibility == IssueRequestAttachmentVisibility.HIDDEN
            and (latest_event.metadata_json or {}).get("hide_context")
            == "public_visibility_suppression"
        )

    def review_attachment(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        reviewer: ActorContext,
        payload: IssueRequestAttachmentReview,
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        self._ensure_actor_can_review_request_scope(
            actor=reviewer,
            issue_request=issue_request,
        )
        attachment = self._repository.get_attachment_by_id_for_update(attachment_id)
        if attachment is None or attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )

        reviewed_at = datetime.now(UTC)
        command = (
            EvidenceTransitionCommand.APPROVE
            if payload.status == IssueRequestAttachmentStatus.APPROVED
            else EvidenceTransitionCommand.REJECT
        )
        try:
            apply_evidence_transition(
                attachment=attachment,
                command=command,
                context=EvidenceTransitionContext(
                    actor_id=reviewer.user_id,
                    actor_role=reviewer.platform_role,
                    review_reason=payload.review_reason,
                    now=reviewed_at,
                ),
                record_event=self._repository.record_attachment_event,
            )
        except EvidenceTransitionError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc
        saved_attachment = self._repository.save_attachment(attachment)

        if issue_request.status == IssueRequestStatus.APPROVED:
            if (
                issue_request.pending_update_created_at is not None
                and not self._has_pending_field_changes(issue_request)
                and not self._repository.has_submitted_attachments(issue_request.id)
            ):
                self._clear_pending_update(issue_request)
                issue_request.review_reason = payload.review_reason.strip() or None
                issue_request.reviewed_by_user_id = reviewer.user_id
                issue_request.reviewed_at = reviewed_at
                self._repository.save(issue_request)
            if payload.status == IssueRequestAttachmentStatus.APPROVED:
                IssueService(self._repository.db).sync_from_issue_request(
                    issue_request=issue_request,
                )

        return saved_attachment

    def hide_attachment_for_moderation(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
        payload: IssueRequestAttachmentHide,
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        self._ensure_actor_can_review_request_scope(
            actor=actor,
            issue_request=issue_request,
        )
        attachment = self._repository.get_attachment_by_id_for_update(attachment_id)
        if attachment is None or attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )

        current_status = IssueRequestAttachmentStatus(attachment.status)
        hide_context = _hide_context_for_status(current_status)
        try:
            apply_evidence_transition(
                attachment=attachment,
                command=EvidenceTransitionCommand.HIDE,
                context=EvidenceTransitionContext(
                    actor_id=actor.user_id,
                    actor_role=actor.platform_role,
                    reason_code=payload.reason_code,
                    internal_reason=payload.internal_reason,
                    public_reason=payload.public_reason,
                    urgent=(
                        current_status
                        == IssueRequestAttachmentStatus.REMOVAL_REQUESTED
                    ),
                    metadata={"hide_context": hide_context},
                ),
                record_event=self._repository.record_attachment_event,
            )
        except EvidenceTransitionError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc

        saved_attachment = self._repository.save_attachment(attachment)
        if issue_request.status == IssueRequestStatus.APPROVED:
            IssueService(self._repository.db).sync_from_issue_request(
                issue_request=issue_request,
            )
        return saved_attachment

    def _require_owned_pending_private_attachment(
        self,
        *,
        issue_request_id: str,
        attachment_id: str,
        actor: ActorContext,
        action_name: str,
    ):
        self._get_active_issue_request_or_404(issue_request_id)
        attachment = self._repository.get_attachment_by_id_for_update(attachment_id)
        if attachment is None or attachment.issue_request_id != issue_request_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )
        if attachment.uploader_user_id != actor.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You cannot {action_name} this evidence.",
            )
        if (
            IssueRequestAttachmentStatus(attachment.status)
            != IssueRequestAttachmentStatus.PENDING_REVIEW
            or IssueRequestAttachmentVisibility(attachment.visibility)
            != IssueRequestAttachmentVisibility.PRIVATE
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Only pending private evidence can be changed before review."
                ),
            )
        return attachment

    def list_review_queue(
        self,
        *,
        limit: int,
        offset: int,
        actor: ActorContext | None = None,
        search: str | None = None,
        assigned_to: str = "all",
        topic: str | None = None,
        scope: str | None = None,
        created_after: datetime | None = None,
        duplicate_check_status: DuplicateCheckStatus | None = None,
    ):
        assigned_to_user_id = actor.user_id if actor and assigned_to == "me" else None
        review_scope_filters = self._review_scope_filters_for_actor(actor)
        return self._repository.list_review_queue_page(
            limit=limit,
            offset=offset,
            search=search,
            assigned_to_user_id=assigned_to_user_id,
            only_unassigned=assigned_to == "unassigned",
            topic=topic,
            scope=scope,
            created_after=created_after,
            duplicate_check_status=duplicate_check_status,
            review_scope_filters=review_scope_filters,
        )

    def assign_reviewer(
        self,
        *,
        issue_request_id: str,
        actor: ActorContext,
        payload: IssueRequestAssignment,
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        self._ensure_actor_can_review_request_scope(
            actor=actor,
            issue_request=issue_request,
        )

        if issue_request.status != IssueRequestStatus.SUBMITTED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only submitted issue requests can be assigned.",
            )

        reviewer_id = payload.assigned_reviewer_user_id
        if reviewer_id is not None:
            reviewer = UserRepository(self._repository.db).get_by_id(reviewer_id)
            if reviewer is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reviewer not found.",
                )
            if reviewer.platform_role not in {
                PlatformRole.MODERATOR,
                PlatformRole.SUPER_MODERATOR,
                PlatformRole.ADMIN,
                PlatformRole.SUPER_ADMIN,
            }:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Reviewer must be a moderator or admin.",
                )
            self._ensure_reviewer_can_be_assigned_to_request(
                reviewer_user_id=reviewer.id,
                reviewer_role=reviewer.platform_role,
                issue_request=issue_request,
            )

        previous_reviewer_id = issue_request.assigned_reviewer_user_id
        issue_request.assigned_reviewer_user_id = reviewer_id
        saved_request = self._repository.save(issue_request)
        AuditLogRepository(self._repository.db).record(
            event_type="issue_request.assignment_changed",
            actor_user_id=actor.user_id,
            target_user_id=reviewer_id,
            metadata_json={
                "issue_request_id": saved_request.id,
                "old_assigned_reviewer_user_id": previous_reviewer_id,
                "new_assigned_reviewer_user_id": reviewer_id,
            },
        )
        return saved_request

    def list_reviewers(self):
        return UserRepository(self._repository.db).list_reviewers()

    def review(
        self,
        *,
        issue_request_id: str,
        reviewer: ActorContext,
        payload: IssueRequestReview,
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        self._ensure_actor_can_review_request_scope(
            actor=reviewer,
            issue_request=issue_request,
        )

        if (
            issue_request.status == IssueRequestStatus.APPROVED
            and issue_request.pending_update_created_at is not None
        ):
            reviewed_at = datetime.now(UTC)
            if payload.status == IssueRequestStatus.DUPLICATE_REDIRECTED:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Approved issue room edits cannot be duplicate redirected.",
                )
            if payload.status == IssueRequestStatus.APPROVED:
                self._apply_pending_update(issue_request)
                issue_request.approved_help_types = _approved_help_types_for_review(
                    requested_help_types=issue_request.requested_help_types,
                    approved_help_types=payload.approved_help_types,
                )
                issue_request.review_reason = payload.review_reason.strip() or None
                issue_request.reviewed_by_user_id = reviewer.user_id
                issue_request.reviewed_at = reviewed_at
                self._repository.review_submitted_attachments(
                    issue_request_id=issue_request.id,
                    status=IssueRequestAttachmentStatus.APPROVED,
                    reviewer_user_id=reviewer.user_id,
                    reviewer_actor_role=reviewer.platform_role,
                    reviewed_at=reviewed_at,
                    review_reason=issue_request.review_reason,
                )
                saved_request = self._repository.save(issue_request)
                IssueService(self._repository.db).sync_from_issue_request(
                    issue_request=saved_request,
                )
                NotificationService(self._repository.db).notify_issue_request_reviewed(
                    issue_request=saved_request,
                )
                return saved_request

            self._repository.review_submitted_attachments(
                issue_request_id=issue_request.id,
                status=IssueRequestAttachmentStatus.REJECTED,
                reviewer_user_id=reviewer.user_id,
                reviewer_actor_role=reviewer.platform_role,
                reviewed_at=reviewed_at,
                review_reason=payload.review_reason.strip() or None,
            )
            self._clear_pending_update(issue_request)
            issue_request.review_reason = payload.review_reason.strip() or None
            issue_request.reviewed_by_user_id = reviewer.user_id
            issue_request.reviewed_at = reviewed_at
            saved_request = self._repository.save(issue_request)
            NotificationService(self._repository.db).notify_issue_request_reviewed(
                issue_request=saved_request,
            )
            return saved_request

        reviewed_at = datetime.now(UTC)
        if payload.status == IssueRequestStatus.DUPLICATE_REDIRECTED:
            duplicate_issue = self._repository.get_active_public_issue_by_id(
                payload.duplicate_of_issue_id or ""
            )
            if duplicate_issue is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Duplicate issue room not found.",
                )

            issue_request.status = IssueRequestStatus.DUPLICATE_REDIRECTED
            issue_request.reviewed_by_user_id = reviewer.user_id
            issue_request.review_reason = payload.review_reason.strip()
            issue_request.reviewed_at = reviewed_at
            issue_request.duplicate_of_issue_id = duplicate_issue.id
            issue_request.duplicate_redirected_at = reviewed_at
            issue_request.assigned_reviewer_user_id = None
            self._repository.review_submitted_attachments(
                issue_request_id=issue_request.id,
                status=IssueRequestAttachmentStatus.REJECTED,
                reviewer_user_id=reviewer.user_id,
                reviewer_actor_role=reviewer.platform_role,
                reviewed_at=reviewed_at,
                review_reason=issue_request.review_reason,
            )
            saved_request = self._repository.save(issue_request)
            NotificationService(self._repository.db).notify_issue_request_reviewed(
                issue_request=saved_request,
            )
            return saved_request

        if (
            issue_request.status != IssueRequestStatus.APPROVED
            and payload.status == IssueRequestStatus.APPROVED
        ):
            self._require_minimum_image_evidence(issue_request.id)

        issue_request.status = IssueRequestStatus(payload.status)
        issue_request.reviewed_by_user_id = reviewer.user_id
        issue_request.review_reason = payload.review_reason.strip() or None
        issue_request.reviewed_at = reviewed_at
        if issue_request.status == IssueRequestStatus.APPROVED:
            issue_request.approved_help_types = _approved_help_types_for_review(
                requested_help_types=issue_request.requested_help_types,
                approved_help_types=payload.approved_help_types,
            )
        self._repository.review_submitted_attachments(
            issue_request_id=issue_request.id,
            status=(
                IssueRequestAttachmentStatus.APPROVED
                if issue_request.status == IssueRequestStatus.APPROVED
                else IssueRequestAttachmentStatus.REJECTED
            ),
            reviewer_user_id=reviewer.user_id,
            reviewer_actor_role=reviewer.platform_role,
            reviewed_at=reviewed_at,
            review_reason=issue_request.review_reason,
        )
        saved_request = self._repository.save(issue_request)

        if saved_request.status == IssueRequestStatus.APPROVED:
            IssueService(self._repository.db).publish_from_issue_request(
                issue_request=saved_request,
                reviewer=reviewer,
            )

        NotificationService(self._repository.db).notify_issue_request_reviewed(
            issue_request=saved_request,
        )
        return saved_request

    def _apply_payload_to_issue_request(
        self,
        *,
        issue_request,
        payload: IssueRequestUpdate,
        room_policy: dict[str, object],
        duplicate_filter_bits: str,
        duplicate_check_status: DuplicateCheckStatus,
        possible_duplicate_issue_request_id: str | None,
    ) -> None:
        issue_request.title = payload.title
        issue_request.description = payload.description
        issue_request.topic = payload.topic
        issue_request.room_type = payload.room_type
        issue_request.room_intent = payload.room_intent
        issue_request.issue_type = payload.issue_type
        issue_request.short_summary = payload.short_summary or issue_request.short_summary
        issue_request.urgency_level = (
            payload.urgency_level or issue_request.urgency_level
        )
        issue_request.why_now = payload.why_now or issue_request.why_now
        issue_request.public_interest_reason = (
            payload.public_interest_reason or issue_request.public_interest_reason
        )
        issue_request.ownership_mode = payload.ownership_mode
        issue_request.comments_policy = room_policy["comments_policy"]
        issue_request.evidence_policy = room_policy["evidence_policy"]
        issue_request.clips_policy = room_policy["clips_policy"]
        issue_request.creator_identity_policy = room_policy["creator_identity_policy"]
        issue_request.affected_groups = payload.affected_groups
        issue_request.affected_scope = payload.affected_scope
        issue_request.impact_started_at = payload.impact_started_at
        issue_request.is_recurring = payload.is_recurring
        issue_request.responsible_parties = payload.responsible_parties
        issue_request.prior_complaint_reference = payload.prior_complaint_reference
        issue_request.official_document_note = payload.official_document_note
        issue_request.desired_outcomes = payload.desired_outcomes
        issue_request.first_public_action = payload.first_public_action
        issue_request.supporting_links = payload.supporting_links
        issue_request.scope = payload.scope
        issue_request.state = payload.state or issue_request.state
        issue_request.district = (
            payload.district if payload.district is not None else issue_request.district
        )
        issue_request.location = payload.location
        issue_request.latitude = payload.latitude
        issue_request.longitude = payload.longitude
        issue_request.evidence_note = payload.evidence_note
        issue_request.show_creator_name = payload.show_creator_name
        issue_request.requested_help_types = payload.requested_help_types
        issue_request.duplicate_filter_bits = duplicate_filter_bits
        issue_request.duplicate_check_status = duplicate_check_status
        issue_request.possible_duplicate_issue_request_id = (
            possible_duplicate_issue_request_id
        )

    def _set_pending_update(
        self,
        *,
        issue_request,
        payload: IssueRequestUpdate,
        room_policy: dict[str, object],
        duplicate_filter_bits: str,
        duplicate_check_status: DuplicateCheckStatus,
        possible_duplicate_issue_request_id: str | None,
    ) -> None:
        issue_request.pending_title = payload.title
        issue_request.pending_description = payload.description
        issue_request.pending_topic = payload.topic
        issue_request.pending_room_type = payload.room_type
        issue_request.pending_room_intent = payload.room_intent
        issue_request.pending_issue_type = payload.issue_type
        issue_request.pending_short_summary = (
            payload.short_summary or issue_request.short_summary
        )
        issue_request.pending_urgency_level = (
            payload.urgency_level or issue_request.urgency_level
        )
        issue_request.pending_why_now = payload.why_now or issue_request.why_now
        issue_request.pending_public_interest_reason = (
            payload.public_interest_reason or issue_request.public_interest_reason
        )
        issue_request.pending_ownership_mode = payload.ownership_mode
        issue_request.pending_comments_policy = room_policy["comments_policy"]
        issue_request.pending_evidence_policy = room_policy["evidence_policy"]
        issue_request.pending_clips_policy = room_policy["clips_policy"]
        issue_request.pending_creator_identity_policy = room_policy[
            "creator_identity_policy"
        ]
        issue_request.pending_affected_groups = payload.affected_groups
        issue_request.pending_affected_scope = payload.affected_scope
        issue_request.pending_impact_started_at = payload.impact_started_at
        issue_request.pending_is_recurring = payload.is_recurring
        issue_request.pending_responsible_parties = payload.responsible_parties
        issue_request.pending_prior_complaint_reference = payload.prior_complaint_reference
        issue_request.pending_official_document_note = payload.official_document_note
        issue_request.pending_desired_outcomes = payload.desired_outcomes
        issue_request.pending_first_public_action = payload.first_public_action
        issue_request.pending_supporting_links = payload.supporting_links
        issue_request.pending_scope = payload.scope
        issue_request.pending_state = payload.state or issue_request.state
        issue_request.pending_district = (
            payload.district if payload.district is not None else issue_request.district
        )
        issue_request.pending_location = payload.location
        issue_request.pending_latitude = payload.latitude
        issue_request.pending_longitude = payload.longitude
        issue_request.pending_evidence_note = payload.evidence_note
        issue_request.pending_show_creator_name = payload.show_creator_name
        issue_request.pending_requested_help_types = payload.requested_help_types
        issue_request.pending_duplicate_filter_bits = duplicate_filter_bits
        issue_request.pending_duplicate_check_status = duplicate_check_status
        issue_request.pending_possible_duplicate_issue_request_id = (
            possible_duplicate_issue_request_id
        )
        issue_request.pending_update_created_at = datetime.now(UTC)

    def _ensure_pending_update_from_current(self, issue_request) -> None:
        if issue_request.pending_update_created_at is not None:
            return

        issue_request.pending_title = issue_request.title
        issue_request.pending_description = issue_request.description
        issue_request.pending_topic = issue_request.topic
        issue_request.pending_room_type = issue_request.room_type
        issue_request.pending_room_intent = issue_request.room_intent
        issue_request.pending_issue_type = issue_request.issue_type
        issue_request.pending_short_summary = issue_request.short_summary
        issue_request.pending_urgency_level = issue_request.urgency_level
        issue_request.pending_why_now = issue_request.why_now
        issue_request.pending_public_interest_reason = (
            issue_request.public_interest_reason
        )
        issue_request.pending_ownership_mode = issue_request.ownership_mode
        issue_request.pending_comments_policy = issue_request.comments_policy
        issue_request.pending_evidence_policy = issue_request.evidence_policy
        issue_request.pending_clips_policy = issue_request.clips_policy
        issue_request.pending_creator_identity_policy = (
            issue_request.creator_identity_policy
        )
        issue_request.pending_affected_groups = list(issue_request.affected_groups or [])
        issue_request.pending_affected_scope = issue_request.affected_scope
        issue_request.pending_impact_started_at = issue_request.impact_started_at
        issue_request.pending_is_recurring = issue_request.is_recurring
        issue_request.pending_responsible_parties = list(
            issue_request.responsible_parties or []
        )
        issue_request.pending_prior_complaint_reference = (
            issue_request.prior_complaint_reference
        )
        issue_request.pending_official_document_note = issue_request.official_document_note
        issue_request.pending_desired_outcomes = list(issue_request.desired_outcomes or [])
        issue_request.pending_first_public_action = issue_request.first_public_action
        issue_request.pending_supporting_links = list(issue_request.supporting_links or [])
        issue_request.pending_scope = issue_request.scope
        issue_request.pending_state = issue_request.state
        issue_request.pending_district = issue_request.district
        issue_request.pending_location = issue_request.location
        issue_request.pending_latitude = issue_request.latitude
        issue_request.pending_longitude = issue_request.longitude
        issue_request.pending_evidence_note = issue_request.evidence_note
        issue_request.pending_show_creator_name = issue_request.show_creator_name
        issue_request.pending_requested_help_types = list(
            issue_request.requested_help_types or []
        )
        issue_request.pending_duplicate_filter_bits = issue_request.duplicate_filter_bits
        issue_request.pending_duplicate_check_status = issue_request.duplicate_check_status
        issue_request.pending_possible_duplicate_issue_request_id = (
            issue_request.possible_duplicate_issue_request_id
        )
        issue_request.pending_update_created_at = datetime.now(UTC)

    def _apply_pending_update(self, issue_request) -> None:
        if issue_request.pending_title is None:
            return

        issue_request.title = issue_request.pending_title
        issue_request.description = issue_request.pending_description or ""
        issue_request.topic = issue_request.pending_topic or issue_request.topic
        issue_request.room_type = (
            issue_request.pending_room_type or issue_request.room_type
        )
        issue_request.room_intent = (
            issue_request.pending_room_intent or issue_request.room_intent
        )
        if issue_request.pending_room_type in {
            RoomType.ISSUE,
            RoomType.PERSONAL_CASE,
            RoomType.ISSUE.value,
            RoomType.PERSONAL_CASE.value,
        }:
            issue_request.issue_type = (
                issue_request.pending_issue_type or issue_request.issue_type
            )
        else:
            issue_request.issue_type = None
        issue_request.short_summary = (
            issue_request.pending_short_summary or issue_request.short_summary
        )
        issue_request.urgency_level = (
            issue_request.pending_urgency_level or issue_request.urgency_level
        )
        issue_request.why_now = issue_request.pending_why_now or issue_request.why_now
        issue_request.public_interest_reason = (
            issue_request.pending_public_interest_reason
            or issue_request.public_interest_reason
        )
        issue_request.ownership_mode = (
            issue_request.pending_ownership_mode or issue_request.ownership_mode
        )
        issue_request.comments_policy = (
            issue_request.pending_comments_policy or issue_request.comments_policy
        )
        issue_request.evidence_policy = (
            issue_request.pending_evidence_policy or issue_request.evidence_policy
        )
        issue_request.clips_policy = (
            issue_request.pending_clips_policy or issue_request.clips_policy
        )
        issue_request.creator_identity_policy = (
            issue_request.pending_creator_identity_policy
            or issue_request.creator_identity_policy
        )
        issue_request.affected_groups = issue_request.pending_affected_groups or []
        issue_request.affected_scope = issue_request.pending_affected_scope
        issue_request.impact_started_at = issue_request.pending_impact_started_at
        issue_request.is_recurring = (
            issue_request.pending_is_recurring
            if issue_request.pending_is_recurring is not None
            else issue_request.is_recurring
        )
        issue_request.responsible_parties = (
            issue_request.pending_responsible_parties or []
        )
        issue_request.prior_complaint_reference = (
            issue_request.pending_prior_complaint_reference
        )
        issue_request.official_document_note = issue_request.pending_official_document_note
        issue_request.desired_outcomes = issue_request.pending_desired_outcomes or []
        issue_request.first_public_action = issue_request.pending_first_public_action
        issue_request.supporting_links = issue_request.pending_supporting_links or []
        issue_request.scope = issue_request.pending_scope or issue_request.scope
        issue_request.state = issue_request.pending_state
        issue_request.district = issue_request.pending_district
        issue_request.location = issue_request.pending_location or issue_request.location
        issue_request.latitude = issue_request.pending_latitude
        issue_request.longitude = issue_request.pending_longitude
        issue_request.evidence_note = issue_request.pending_evidence_note or ""
        issue_request.show_creator_name = (
            issue_request.pending_show_creator_name
            if issue_request.pending_show_creator_name is not None
            else issue_request.show_creator_name
        )
        issue_request.requested_help_types = issue_request.pending_requested_help_types or []
        issue_request.approved_help_types = issue_request.requested_help_types
        issue_request.duplicate_filter_bits = issue_request.pending_duplicate_filter_bits
        issue_request.duplicate_check_status = (
            issue_request.pending_duplicate_check_status or DuplicateCheckStatus.CLEAR
        )
        issue_request.possible_duplicate_issue_request_id = (
            issue_request.pending_possible_duplicate_issue_request_id
        )
        self._clear_pending_update(issue_request)

    def _clear_pending_update(self, issue_request) -> None:
        issue_request.pending_title = None
        issue_request.pending_description = None
        issue_request.pending_topic = None
        issue_request.pending_room_type = None
        issue_request.pending_room_intent = None
        issue_request.pending_issue_type = None
        issue_request.pending_short_summary = None
        issue_request.pending_urgency_level = None
        issue_request.pending_why_now = None
        issue_request.pending_public_interest_reason = None
        issue_request.pending_ownership_mode = None
        issue_request.pending_comments_policy = None
        issue_request.pending_evidence_policy = None
        issue_request.pending_clips_policy = None
        issue_request.pending_creator_identity_policy = None
        issue_request.pending_affected_groups = None
        issue_request.pending_affected_scope = None
        issue_request.pending_impact_started_at = None
        issue_request.pending_is_recurring = None
        issue_request.pending_responsible_parties = None
        issue_request.pending_prior_complaint_reference = None
        issue_request.pending_official_document_note = None
        issue_request.pending_desired_outcomes = None
        issue_request.pending_first_public_action = None
        issue_request.pending_supporting_links = None
        issue_request.pending_scope = None
        issue_request.pending_state = None
        issue_request.pending_district = None
        issue_request.pending_location = None
        issue_request.pending_latitude = None
        issue_request.pending_longitude = None
        issue_request.pending_evidence_note = None
        issue_request.pending_show_creator_name = None
        issue_request.pending_requested_help_types = None
        issue_request.pending_duplicate_filter_bits = None
        issue_request.pending_duplicate_check_status = None
        issue_request.pending_possible_duplicate_issue_request_id = None
        issue_request.pending_update_created_at = None

    def _has_pending_field_changes(self, issue_request) -> bool:
        rows = [
            (issue_request.title, issue_request.pending_title),
            (issue_request.description, issue_request.pending_description),
            (issue_request.topic, issue_request.pending_topic),
            (issue_request.room_type, issue_request.pending_room_type),
            (issue_request.room_intent, issue_request.pending_room_intent),
            (issue_request.issue_type, issue_request.pending_issue_type),
            (issue_request.short_summary, issue_request.pending_short_summary),
            (issue_request.urgency_level, issue_request.pending_urgency_level),
            (issue_request.why_now, issue_request.pending_why_now),
            (
                issue_request.public_interest_reason,
                issue_request.pending_public_interest_reason,
            ),
            (issue_request.ownership_mode, issue_request.pending_ownership_mode),
            (issue_request.comments_policy, issue_request.pending_comments_policy),
            (issue_request.evidence_policy, issue_request.pending_evidence_policy),
            (issue_request.clips_policy, issue_request.pending_clips_policy),
            (
                issue_request.creator_identity_policy,
                issue_request.pending_creator_identity_policy,
            ),
            (issue_request.affected_groups, issue_request.pending_affected_groups),
            (issue_request.affected_scope, issue_request.pending_affected_scope),
            (issue_request.impact_started_at, issue_request.pending_impact_started_at),
            (issue_request.is_recurring, issue_request.pending_is_recurring),
            (
                issue_request.responsible_parties,
                issue_request.pending_responsible_parties,
            ),
            (
                issue_request.prior_complaint_reference,
                issue_request.pending_prior_complaint_reference,
            ),
            (
                issue_request.official_document_note,
                issue_request.pending_official_document_note,
            ),
            (issue_request.desired_outcomes, issue_request.pending_desired_outcomes),
            (issue_request.first_public_action, issue_request.pending_first_public_action),
            (issue_request.supporting_links, issue_request.pending_supporting_links),
            (issue_request.scope, issue_request.pending_scope),
            (issue_request.state, issue_request.pending_state),
            (issue_request.district, issue_request.pending_district),
            (issue_request.location, issue_request.pending_location),
            (issue_request.latitude, issue_request.pending_latitude),
            (issue_request.longitude, issue_request.pending_longitude),
            (issue_request.evidence_note, issue_request.pending_evidence_note),
            (issue_request.show_creator_name, issue_request.pending_show_creator_name),
            (
                issue_request.requested_help_types,
                issue_request.pending_requested_help_types,
            ),
            (
                issue_request.duplicate_check_status,
                issue_request.pending_duplicate_check_status,
            ),
            (
                issue_request.duplicate_filter_bits,
                issue_request.pending_duplicate_filter_bits,
            ),
            (
                issue_request.possible_duplicate_issue_request_id,
                issue_request.pending_possible_duplicate_issue_request_id,
            ),
        ]
        return any(pending is not None and current != pending for current, pending in rows)

    def _find_possible_duplicate_issue_request_id(
        self,
        *,
        payload: IssueRequestCreate,
        duplicate_filter_bits: str,
        exclude_issue_request_id: str | None = None,
    ) -> str | None:
        candidates = self._repository.list_duplicate_candidates(
            topic=payload.topic,
            scope=payload.scope,
            exclude_issue_request_id=exclude_issue_request_id,
        )
        for candidate in candidates:
            if is_possible_duplicate(
                duplicate_filter_bits,
                candidate.duplicate_filter_bits,
            ):
                return candidate.id
        return None

    def _ensure_actor_can_create_for_scope(
        self,
        *,
        actor: ActorContext,
        payload: IssueRequestCreate,
    ) -> None:
        actor_role = PlatformRole(actor.platform_role)
        if actor_role in {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}:
            return
        if actor_role not in {PlatformRole.MODERATOR, PlatformRole.SUPER_MODERATOR}:
            return
        if not payload.state or not payload.state.strip():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Moderator issue creation requires an assigned state.",
            )
        allowed = ModeratorRepository(self._repository.db).can_user_perform_in_state(
            user_id=actor.user_id,
            action=ModeratorAction.CREATE_ISSUE_REQUESTS,
            state=payload.state,
            district=payload.district,
            topic=payload.topic,
        )
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only create room requests inside your moderator assignment.",
            )

    def _should_auto_approve_on_create(
        self,
        *,
        actor: ActorContext,
        duplicate_check_status: DuplicateCheckStatus,
    ) -> bool:
        if duplicate_check_status != DuplicateCheckStatus.CLEAR:
            return False
        return checker.can(
            actor,
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.AUTO_APPROVE,
            self._repository.db,
        )

    def _review_scope_filters_for_actor(
        self, actor: ActorContext | None
    ) -> list[dict[str, object]] | None:
        if actor is None or PlatformRole(actor.platform_role) not in {
            PlatformRole.MODERATOR,
            PlatformRole.SUPER_MODERATOR,
        }:
            return None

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

    def _ensure_actor_can_review_request_scope(
        self,
        *,
        actor: ActorContext,
        issue_request,
    ) -> None:
        if PlatformRole(actor.platform_role) not in {
            PlatformRole.MODERATOR,
            PlatformRole.SUPER_MODERATOR,
        }:
            return
        self._ensure_user_can_review_request_scope(
            user_id=actor.user_id,
            issue_request=issue_request,
        )

    def _ensure_actor_can_view_attachment_metadata(
        self,
        *,
        actor: ActorContext,
        issue_request,
    ) -> None:
        if issue_request.creator_user_id == actor.user_id:
            return

        can_view_queue = checker.can(
            actor,
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.VIEW_QUEUE,
            self._repository.db,
        )
        if not can_view_queue:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot view this issue request.",
            )

        actor_role = PlatformRole(actor.platform_role)
        if actor_role in {PlatformRole.MODERATOR, PlatformRole.SUPER_MODERATOR}:
            self._ensure_user_can_review_request_scope(
                user_id=actor.user_id,
                issue_request=issue_request,
            )

    def _requester_attachment_response(
        self,
        *,
        issue_request,
        attachment,
        actor: ActorContext,
    ) -> IssueRequestAttachmentRequesterResponse:
        response = IssueRequestAttachmentRequesterResponse.model_validate(attachment)
        return response.model_copy(
            update={
                "allowed_actions": self._allowed_attachment_actions(
                    actor=actor,
                    issue_request=issue_request,
                    attachment=attachment,
                )
            }
        )

    def _moderator_attachment_response(
        self,
        *,
        issue_request,
        attachment,
        actor: ActorContext,
    ) -> IssueRequestAttachmentModeratorResponse:
        response = IssueRequestAttachmentModeratorResponse.model_validate(attachment)
        return response.model_copy(
            update={
                "allowed_actions": self._allowed_attachment_actions(
                    actor=actor,
                    issue_request=issue_request,
                    attachment=attachment,
                )
            }
        )

    def _allowed_attachment_actions(
        self,
        *,
        actor: ActorContext,
        issue_request,
        attachment,
    ):
        can_review_scope = self._actor_can_review_request_scope(
            actor=actor,
            issue_request=issue_request,
        )
        can_restore_public_suppressed_hidden = (
            IssueRequestAttachmentStatus(attachment.status)
            == IssueRequestAttachmentStatus.HIDDEN
            and self._hidden_state_is_public_visibility_suppression(
                attachment_id=attachment.id
            )
        )
        return list(
            allowed_evidence_actions(
                actor=actor,
                issue_request=issue_request,
                attachment=attachment,
                can_review_scope=can_review_scope,
                can_restore_public_suppressed_hidden=can_restore_public_suppressed_hidden,
            )
        )

    def _actor_can_review_request_scope(
        self,
        *,
        actor: ActorContext,
        issue_request,
    ) -> bool:
        actor_role = PlatformRole(actor.platform_role)
        if actor_role not in {PlatformRole.MODERATOR, PlatformRole.SUPER_MODERATOR}:
            return False
        try:
            self._ensure_user_can_review_request_scope(
                user_id=actor.user_id,
                issue_request=issue_request,
            )
        except HTTPException:
            return False
        return True

    def _ensure_actor_can_resolve_evidence_removal(
        self,
        *,
        actor: ActorContext,
        issue_request,
    ) -> None:
        actor_role = PlatformRole(actor.platform_role)
        if actor_role in {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}:
            return
        if actor_role != PlatformRole.SUPER_MODERATOR:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only super moderators or admins can resolve evidence removal requests.",
            )
        self._ensure_user_can_review_request_scope(
            user_id=actor.user_id,
            issue_request=issue_request,
        )

    @staticmethod
    def _ensure_actor_can_force_remove_evidence(*, actor: ActorContext) -> None:
        actor_role = PlatformRole(actor.platform_role)
        if actor_role in {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}:
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can force remove evidence.",
        )

    def _ensure_reviewer_can_be_assigned_to_request(
        self,
        *,
        reviewer_user_id: str,
        reviewer_role: PlatformRole,
        issue_request,
    ) -> None:
        if reviewer_role not in {PlatformRole.MODERATOR, PlatformRole.SUPER_MODERATOR}:
            return
        self._ensure_user_can_review_request_scope(
            user_id=reviewer_user_id,
            issue_request=issue_request,
        )

    def _ensure_user_can_review_request_scope(
        self,
        *,
        user_id: str,
        issue_request,
    ) -> None:
        if not issue_request.state or not issue_request.state.strip():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This room request is missing state scope for moderator review.",
            )
        allowed = ModeratorRepository(self._repository.db).can_user_perform_in_state(
            user_id=user_id,
            action=ModeratorAction.REVIEW_ISSUE_REQUESTS,
            state=issue_request.state,
            district=issue_request.district,
            topic=issue_request.topic,
        )
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only review room requests inside your moderator assignment.",
            )

    def _require_minimum_image_evidence(self, issue_request_id: str) -> None:
        image_count = self._repository.count_reviewable_image_attachments(
            issue_request_id
        )
        if image_count < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "At least two evidence images are required before approval. "
                    f"This request has {image_count} reviewable image files."
                ),
            )

    def _require_evidence_upload_allowed(self, issue_request: IssueRequest) -> None:
        if issue_request.evidence_policy == IssueEvidencePolicy.DISABLED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Evidence uploads are disabled for this issue room.",
            )

    def _require_ordinary_evidence_upload_allowed(
        self, issue_request: IssueRequest
    ) -> None:
        self._require_evidence_upload_allowed(issue_request)
        if issue_request.status not in {
            IssueRequestStatus.SUBMITTED,
            IssueRequestStatus.APPROVED,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Evidence can only be added to open or approved requests.",
            )

    def _require_rejected_evidence_replacement_allowed(
        self, issue_request: IssueRequest
    ) -> None:
        self._require_evidence_upload_allowed(issue_request)

    def _require_evidence_removal_request_allowed(
        self, issue_request: IssueRequest
    ) -> None:
        self._require_evidence_upload_allowed(issue_request)
        if issue_request.status not in {
            IssueRequestStatus.SUBMITTED,
            IssueRequestStatus.APPROVED,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Evidence removal can only be requested on open or approved requests."
                ),
            )

    def _require_creator(
        self,
        issue_request_id: str,
        actor: ActorContext,
        forbidden_detail: str = "You cannot add evidence to this issue request.",
    ):
        issue_request = self._get_active_issue_request_or_404(issue_request_id)
        if issue_request.creator_user_id != actor.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=forbidden_detail,
            )
        return issue_request

    def _build_storage_key(self, *, issue_request_id: str, file_name: str) -> str:
        suffix = PurePosixPath(file_name).name.strip() or "attachment"
        return f"issue-requests/{issue_request_id}/{uuid4()}-{suffix}"

    def _ensure_actor_can_download_attachment(
        self,
        *,
        actor: ActorContext,
        issue_request: IssueRequest,
        attachment,
    ) -> None:
        attachment_status = IssueRequestAttachmentStatus(attachment.status)
        attachment_visibility = IssueRequestAttachmentVisibility(attachment.visibility)

        if attachment_status in {
            IssueRequestAttachmentStatus.HIDDEN,
            IssueRequestAttachmentStatus.CANCELLED,
            IssueRequestAttachmentStatus.REMOVED,
        }:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found.",
            )

        if (
            attachment_status
            in {
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            }
            and attachment_visibility == IssueRequestAttachmentVisibility.PUBLIC
        ):
            return

        if (
            attachment_status
            in {
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentStatus.REJECTED,
            }
            and attachment_visibility == IssueRequestAttachmentVisibility.PRIVATE
        ):
            if attachment.uploader_user_id == actor.user_id:
                return
            if self._can_actor_download_private_review_evidence(
                actor=actor,
                issue_request=issue_request,
            ):
                return

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found.",
        )

    def _can_actor_download_private_review_evidence(
        self,
        *,
        actor: ActorContext,
        issue_request: IssueRequest,
    ) -> bool:
        actor_role = PlatformRole(actor.platform_role)
        if actor_role in {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}:
            return True
        if actor_role not in {PlatformRole.MODERATOR, PlatformRole.SUPER_MODERATOR}:
            return False
        try:
            self._ensure_user_can_review_request_scope(
                user_id=actor.user_id,
                issue_request=issue_request,
            )
        except HTTPException:
            return False
        return True

    def _attachment_type_for_content_type(self, content_type: str):
        from crox.issue_requests.models import IssueRequestAttachmentType

        if content_type.startswith("image/"):
            return IssueRequestAttachmentType.IMAGE
        if content_type.startswith("video/"):
            return IssueRequestAttachmentType.VIDEO
        if content_type.startswith("audio/"):
            return IssueRequestAttachmentType.AUDIO
        if content_type in {
            "application/pdf",
            "text/plain",
            "text/csv",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }:
            return IssueRequestAttachmentType.DOCUMENT
        return IssueRequestAttachmentType.OTHER


def _hide_context_for_status(
    attachment_status: IssueRequestAttachmentStatus,
) -> str:
    if attachment_status == IssueRequestAttachmentStatus.PENDING_REVIEW:
        return "moderation_quarantine"
    if attachment_status == IssueRequestAttachmentStatus.APPROVED:
        return "public_visibility_suppression"
    if attachment_status == IssueRequestAttachmentStatus.REMOVAL_REQUESTED:
        return "urgent_removal_review_hide"
    return "invalid_hide_source"


def _attachment_can_be_force_removed(attachment) -> bool:
    attachment_status = IssueRequestAttachmentStatus(attachment.status)
    attachment_visibility = IssueRequestAttachmentVisibility(attachment.visibility)
    return (
        (
            attachment_status == IssueRequestAttachmentStatus.APPROVED
            and attachment_visibility == IssueRequestAttachmentVisibility.PUBLIC
        )
        or (
            attachment_status == IssueRequestAttachmentStatus.REMOVAL_REQUESTED
            and attachment_visibility
            in {
                IssueRequestAttachmentVisibility.PUBLIC,
                IssueRequestAttachmentVisibility.HIDDEN,
            }
        )
        or (
            attachment_status == IssueRequestAttachmentStatus.HIDDEN
            and attachment_visibility == IssueRequestAttachmentVisibility.HIDDEN
        )
    )


def _approved_help_types_for_review(
    *,
    requested_help_types: list[str],
    approved_help_types: list[str] | None,
) -> list[str]:
    if approved_help_types is None:
        return list(requested_help_types or [])
    requested = set(requested_help_types or [])
    return [help_type for help_type in approved_help_types if help_type in requested]


def _room_policy_for_payload(payload: IssueRequestCreate) -> dict[str, object]:
    if payload.ownership_mode == IssueOwnershipMode.PERSONAL_ISSUE:
        return {
            "comments_policy": payload.comments_policy
            or IssueCommentPolicy.MODERATORS_ONLY,
            "evidence_policy": payload.evidence_policy or IssueEvidencePolicy.OWNER_ONLY,
            "clips_policy": payload.clips_policy or IssueClipPolicy.DISABLED,
            "creator_identity_policy": payload.creator_identity_policy
            or (
                IssueCreatorIdentityPolicy.SHOW_CREATOR
                if payload.show_creator_name
                else IssueCreatorIdentityPolicy.HIDE_CREATOR_PUBLICLY
            ),
        }

    return {
        "comments_policy": payload.comments_policy or IssueCommentPolicy.PUBLIC_OPEN,
        "evidence_policy": payload.evidence_policy
        or IssueEvidencePolicy.APPROVED_CONTRIBUTORS,
        "clips_policy": payload.clips_policy or IssueClipPolicy.APPROVED_CONTRIBUTORS,
        "creator_identity_policy": payload.creator_identity_policy
        or (
            IssueCreatorIdentityPolicy.SHOW_CREATOR
            if payload.show_creator_name
            else IssueCreatorIdentityPolicy.HIDE_CREATOR_PUBLICLY
        ),
    }
