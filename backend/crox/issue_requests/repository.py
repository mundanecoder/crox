from datetime import UTC, datetime

from sqlalchemy import and_, desc, func, or_, select, update
from sqlalchemy.orm import Session

from crox.issue_requests.evidence_transitions import (
    EvidenceLifecycleEventDraft,
    EvidenceTransitionCommand,
    EvidenceTransitionContext,
    EvidenceTransitionError,
    apply_evidence_transition,
)
from crox.issue_requests.models import (
    DuplicateCheckStatus,
    IssueRequestAttachment,
    IssueRequestAttachmentEvent,
    IssueRequestAttachmentEventType,
    IssueRequestEvidenceType,
    IssueRequestAttachmentStatus,
    IssueRequestAttachmentType,
    IssueRequestAttachmentVisibility,
    visibility_for_attachment_status,
    IssueRequest,
    IssueRequestRetentionStatus,
    IssueRequestStatus,
    IssueRequestTombstoneReason,
)


class IssueRequestRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    @property
    def db(self) -> Session:
        return self._db

    def create(
        self,
        *,
        creator_user_id: str,
        title: str,
        description: str,
        topic: str,
        room_type: str,
        room_intent: str,
        issue_type: str | None,
        short_summary: str | None,
        urgency_level: str | None,
        why_now: str | None,
        public_interest_reason: str | None,
        ownership_mode: str,
        comments_policy: str,
        evidence_policy: str,
        clips_policy: str,
        creator_identity_policy: str,
        affected_groups: list[str],
        affected_scope: str | None,
        impact_started_at: str | None,
        is_recurring: bool,
        responsible_parties: list[str],
        prior_complaint_reference: str | None,
        official_document_note: str | None,
        desired_outcomes: list[str],
        first_public_action: str | None,
        supporting_links: list[str],
        scope: str,
        state: str | None,
        district: str | None,
        location: str,
        latitude: float | None,
        longitude: float | None,
        evidence_note: str,
        show_creator_name: bool,
        requested_help_types: list[str],
        duplicate_check_status: DuplicateCheckStatus,
        duplicate_filter_bits: str,
        possible_duplicate_issue_request_id: str | None,
    ) -> IssueRequest:
        issue_request = IssueRequest(
            creator_user_id=creator_user_id,
            title=title,
            description=description,
            topic=topic,
            room_type=room_type,
            room_intent=room_intent,
            issue_type=issue_type,
            short_summary=short_summary,
            urgency_level=urgency_level,
            why_now=why_now,
            public_interest_reason=public_interest_reason,
            ownership_mode=ownership_mode,
            comments_policy=comments_policy,
            evidence_policy=evidence_policy,
            clips_policy=clips_policy,
            creator_identity_policy=creator_identity_policy,
            affected_groups=affected_groups,
            affected_scope=affected_scope,
            impact_started_at=impact_started_at,
            is_recurring=is_recurring,
            responsible_parties=responsible_parties,
            prior_complaint_reference=prior_complaint_reference,
            official_document_note=official_document_note,
            desired_outcomes=desired_outcomes,
            first_public_action=first_public_action,
            supporting_links=supporting_links,
            scope=scope,
            state=state,
            district=district,
            location=location,
            latitude=latitude,
            longitude=longitude,
            evidence_note=evidence_note,
            show_creator_name=show_creator_name,
            requested_help_types=requested_help_types,
            approved_help_types=[],
            duplicate_check_status=duplicate_check_status,
            duplicate_filter_bits=duplicate_filter_bits,
            possible_duplicate_issue_request_id=possible_duplicate_issue_request_id,
            status=IssueRequestStatus.SUBMITTED,
        )
        self._db.add(issue_request)
        self._db.flush()
        self._db.refresh(issue_request)
        return issue_request

    def list_by_creator(self, creator_user_id: str) -> list[IssueRequest]:
        return list(
            self._db.scalars(
                select(IssueRequest)
                .where(IssueRequest.creator_user_id == creator_user_id)
                .where(
                    IssueRequest.retention_status == IssueRequestRetentionStatus.ACTIVE
                )
                .order_by(desc(IssueRequest.created_at))
            )
        )

    def list_review_queue(self) -> list[IssueRequest]:
        return list(
            self._db.scalars(
                select(IssueRequest)
                .where(IssueRequest.status == IssueRequestStatus.SUBMITTED)
                .where(
                    IssueRequest.retention_status == IssueRequestRetentionStatus.ACTIVE
                )
                .order_by(desc(IssueRequest.created_at))
            )
        )

    def list_review_queue_page(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        assigned_to_user_id: str | None = None,
        only_unassigned: bool = False,
        topic: str | None = None,
        scope: str | None = None,
        created_after: datetime | None = None,
        duplicate_check_status: DuplicateCheckStatus | None = None,
        review_scope_filters: list[dict[str, object]] | None = None,
    ) -> tuple[list[IssueRequest], int]:
        query = select(IssueRequest).where(
            IssueRequest.retention_status == IssueRequestRetentionStatus.ACTIVE,
            or_(
                IssueRequest.status == IssueRequestStatus.SUBMITTED,
                IssueRequest.pending_update_created_at.is_not(None),
            )
        )
        count_query = (
            select(func.count())
            .select_from(IssueRequest)
            .where(
                IssueRequest.retention_status == IssueRequestRetentionStatus.ACTIVE,
                or_(
                    IssueRequest.status == IssueRequestStatus.SUBMITTED,
                    IssueRequest.pending_update_created_at.is_not(None),
                )
            )
        )
        filters = []

        normalized_search = search.strip() if search else ""
        if normalized_search:
            pattern = f"%{normalized_search.lower()}%"
            filters.append(
                or_(
                    func.lower(IssueRequest.title).like(pattern),
                    func.lower(IssueRequest.description).like(pattern),
                    func.lower(IssueRequest.location).like(pattern),
                    func.lower(IssueRequest.topic).like(pattern),
                )
            )

        if duplicate_check_status is not None:
            filters.append(
                IssueRequest.duplicate_check_status == duplicate_check_status.value
            )

        if assigned_to_user_id is not None:
            filters.append(
                IssueRequest.assigned_reviewer_user_id == assigned_to_user_id
            )

        if only_unassigned:
            filters.append(IssueRequest.assigned_reviewer_user_id.is_(None))

        normalized_topic = topic.strip().lower() if topic else ""
        if normalized_topic:
            filters.append(func.lower(IssueRequest.topic) == normalized_topic)

        normalized_scope = scope.strip().lower() if scope else ""
        if normalized_scope:
            filters.append(func.lower(IssueRequest.scope) == normalized_scope)

        if created_after is not None:
            filters.append(IssueRequest.created_at >= created_after)

        if review_scope_filters is not None:
            scope_conditions = []
            for review_scope_filter in review_scope_filters:
                state = _normalize_scope_text(review_scope_filter.get("state"))
                if not state:
                    continue

                conditions = [func.lower(IssueRequest.state) == state]
                district = _normalize_scope_text(review_scope_filter.get("district"))
                if district:
                    conditions.append(func.lower(IssueRequest.district) == district)

                topics = {
                    _normalize_scope_text(topic)
                    for topic in review_scope_filter.get("topics") or []
                    if _normalize_scope_text(topic)
                }
                if topics:
                    conditions.append(func.lower(IssueRequest.topic).in_(topics))

                scope_conditions.append(and_(*conditions))

            if not scope_conditions:
                return [], 0
            filters.append(or_(*scope_conditions))

        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        total = self._db.scalar(count_query) or 0
        issue_requests = list(
            self._db.scalars(
                query.order_by(desc(IssueRequest.created_at))
                .limit(limit)
                .offset(offset)
            )
        )
        return issue_requests, total

    def list_duplicate_candidates(
        self,
        *,
        topic: str,
        scope: str,
        exclude_issue_request_id: str | None = None,
    ) -> list[IssueRequest]:
        query = (
            select(IssueRequest)
            .where(IssueRequest.topic == topic)
            .where(IssueRequest.scope == scope)
            .where(IssueRequest.duplicate_filter_bits.is_not(None))
            .where(IssueRequest.retention_status == IssueRequestRetentionStatus.ACTIVE)
            .where(
                IssueRequest.status.in_(
                    [IssueRequestStatus.SUBMITTED, IssueRequestStatus.APPROVED]
                )
            )
            .order_by(desc(IssueRequest.created_at))
        )
        if exclude_issue_request_id is not None:
            query = query.where(IssueRequest.id != exclude_issue_request_id)
        return list(self._db.scalars(query))

    def get_by_id(self, issue_request_id: str) -> IssueRequest | None:
        return self._db.get(IssueRequest, issue_request_id)

    def get_active_by_id(self, issue_request_id: str) -> IssueRequest | None:
        return self._db.scalar(
            select(IssueRequest).where(
                IssueRequest.id == issue_request_id,
                IssueRequest.retention_status == IssueRequestRetentionStatus.ACTIVE,
            )
        )

    def has_linked_public_issue(self, issue_request_id: str) -> bool:
        from crox.issues.models import Issue

        return (
            self._db.scalar(
                select(Issue.id).where(Issue.source_issue_request_id == issue_request_id)
            )
            is not None
        )

    def get_active_public_issue_by_id(self, issue_id: str):
        from crox.issues.models import Issue, IssueStatus

        return self._db.scalar(
            select(Issue).where(
                Issue.id == issue_id,
                Issue.status != IssueStatus.ARCHIVED,
            )
        )

    def create_attachment(
        self,
        *,
        issue_request_id: str,
        uploader_user_id: str,
        attachment_type: IssueRequestAttachmentType,
        file_name: str,
        content_type: str,
        size_bytes: int,
        storage_key: str,
        evidence_type: IssueRequestEvidenceType = IssueRequestEvidenceType.OTHER,
        actor_role: str | None = None,
        replaces_evidence_id: str | None = None,
        event_type: IssueRequestAttachmentEventType = (
            IssueRequestAttachmentEventType.EVIDENCE_UPLOADED
        ),
        event_metadata: dict | None = None,
    ) -> IssueRequestAttachment:
        attachment = IssueRequestAttachment(
            issue_request_id=issue_request_id,
            uploader_user_id=uploader_user_id,
            attachment_type=attachment_type,
            evidence_type=evidence_type,
            replaces_evidence_id=replaces_evidence_id,
            file_name=file_name,
            content_type=content_type,
            size_bytes=size_bytes,
            storage_key=storage_key,
            visibility=visibility_for_attachment_status(
                IssueRequestAttachmentStatus.PENDING_REVIEW
            ),
        )
        self._db.add(attachment)
        self._db.flush()
        self.record_attachment_event(
            EvidenceLifecycleEventDraft(
                event_type=event_type,
                request_id=issue_request_id,
                room_id=None,
                evidence_id=attachment.id,
                actor_id=uploader_user_id,
                actor_role=actor_role,
                from_status=None,
                to_status=IssueRequestAttachmentStatus.PENDING_REVIEW,
                from_visibility=None,
                to_visibility=IssueRequestAttachmentVisibility.PRIVATE,
                reason_code=None,
                internal_reason=None,
                public_reason=None,
                metadata=event_metadata or {},
                created_at=attachment.created_at,
            )
        )
        self._db.refresh(attachment)
        return attachment

    def record_attachment_event(
        self,
        event: EvidenceLifecycleEventDraft,
    ) -> IssueRequestAttachmentEvent:
        attachment_event = IssueRequestAttachmentEvent(
            event_type=event.event_type,
            request_id=event.request_id,
            room_id=event.room_id,
            evidence_id=event.evidence_id,
            actor_id=event.actor_id,
            actor_role=event.actor_role,
            from_status=event.from_status,
            to_status=event.to_status,
            from_visibility=event.from_visibility,
            to_visibility=event.to_visibility,
            reason_code=event.reason_code,
            internal_reason=event.internal_reason,
            public_reason=event.public_reason,
            metadata_json=event.metadata,
            created_at=event.created_at,
        )
        self._db.add(attachment_event)
        self._db.flush()
        return attachment_event

    def list_attachment_events(
        self,
        *,
        attachment_id: str,
    ) -> list[IssueRequestAttachmentEvent]:
        return list(
            self._db.scalars(
                select(IssueRequestAttachmentEvent)
                .where(IssueRequestAttachmentEvent.evidence_id == attachment_id)
                .order_by(
                    IssueRequestAttachmentEvent.created_at,
                    IssueRequestAttachmentEvent.event_id,
                )
            )
        )

    def list_attachments(self, issue_request_id: str) -> list[IssueRequestAttachment]:
        return list(
            self._db.scalars(
                select(IssueRequestAttachment)
                .where(IssueRequestAttachment.issue_request_id == issue_request_id)
                .where(
                    IssueRequestAttachment.status
                    != IssueRequestAttachmentStatus.CANCELLED
                )
                .order_by(desc(IssueRequestAttachment.created_at))
            )
        )

    def review_submitted_attachments(
        self,
        *,
        issue_request_id: str,
        status: IssueRequestAttachmentStatus,
        reviewer_user_id: str,
        reviewer_actor_role: str | None = None,
        reviewed_at: datetime,
        review_reason: str | None = None,
    ) -> list[IssueRequestAttachment]:
        if status == IssueRequestAttachmentStatus.APPROVED:
            command = EvidenceTransitionCommand.APPROVE
        elif status == IssueRequestAttachmentStatus.REJECTED:
            command = EvidenceTransitionCommand.REJECT
        else:
            raise EvidenceTransitionError(
                command=EvidenceTransitionCommand.APPROVE,
                current_status=IssueRequestAttachmentStatus.PENDING_REVIEW,
                message=(
                    "bulk attachment review status must be approved or rejected; "
                    f"received {status.value}."
                ),
            )
        attachments = list(
            self._db.scalars(
                select(IssueRequestAttachment)
                .where(
                    IssueRequestAttachment.issue_request_id == issue_request_id,
                    IssueRequestAttachment.status
                    == IssueRequestAttachmentStatus.PENDING_REVIEW,
                )
                .with_for_update()
            )
        )
        for attachment in attachments:
            apply_evidence_transition(
                attachment=attachment,
                command=command,
                context=EvidenceTransitionContext(
                    actor_id=reviewer_user_id,
                    actor_role=reviewer_actor_role,
                    review_reason=review_reason,
                    now=reviewed_at,
                ),
                record_event=self.record_attachment_event,
            )
            self._db.add(attachment)
        self._db.flush()
        return attachments

    def get_attachment_by_id(
        self, attachment_id: str
    ) -> IssueRequestAttachment | None:
        return self._db.get(IssueRequestAttachment, attachment_id)

    def get_attachment_by_id_for_update(
        self,
        attachment_id: str,
    ) -> IssueRequestAttachment | None:
        return self._db.scalars(
            select(IssueRequestAttachment)
            .where(IssueRequestAttachment.id == attachment_id)
            .with_for_update()
        ).first()

    def update_pending_attachment_evidence_type(
        self,
        *,
        attachment: IssueRequestAttachment,
        evidence_type: IssueRequestEvidenceType,
        actor_user_id: str,
        actor_role: str | None,
        updated_at: datetime | None = None,
    ) -> IssueRequestAttachment:
        updated_at = updated_at or datetime.now(UTC)
        old_evidence_type = IssueRequestEvidenceType(attachment.evidence_type)
        attachment.evidence_type = evidence_type
        self._db.add(attachment)
        self.record_attachment_event(
            EvidenceLifecycleEventDraft(
                event_type=IssueRequestAttachmentEventType.EVIDENCE_TYPE_UPDATED,
                request_id=attachment.issue_request_id,
                room_id=None,
                evidence_id=attachment.id,
                actor_id=actor_user_id,
                actor_role=actor_role,
                from_status=IssueRequestAttachmentStatus(attachment.status),
                to_status=IssueRequestAttachmentStatus(attachment.status),
                from_visibility=IssueRequestAttachmentVisibility(attachment.visibility),
                to_visibility=IssueRequestAttachmentVisibility(attachment.visibility),
                reason_code=None,
                internal_reason=None,
                public_reason=None,
                metadata={
                    "old_evidence_type": old_evidence_type.value,
                    "new_evidence_type": evidence_type.value,
                },
                created_at=updated_at,
            )
        )
        self._db.flush()
        self._db.refresh(attachment)
        return attachment

    def cancel_pending_attachment(
        self,
        *,
        attachment: IssueRequestAttachment,
        actor_user_id: str,
        actor_role: str | None,
        cancelled_at: datetime | None = None,
    ) -> IssueRequestAttachment:
        cancelled_at = cancelled_at or datetime.now(UTC)
        from_status = IssueRequestAttachmentStatus(attachment.status)
        from_visibility = IssueRequestAttachmentVisibility(attachment.visibility)
        attachment.status = IssueRequestAttachmentStatus.CANCELLED
        attachment.visibility = IssueRequestAttachmentVisibility.HIDDEN
        self._db.add(attachment)
        self.record_attachment_event(
            EvidenceLifecycleEventDraft(
                event_type=(
                    IssueRequestAttachmentEventType.EVIDENCE_DELETED_BEFORE_REVIEW
                ),
                request_id=attachment.issue_request_id,
                room_id=None,
                evidence_id=attachment.id,
                actor_id=actor_user_id,
                actor_role=actor_role,
                from_status=from_status,
                to_status=IssueRequestAttachmentStatus.CANCELLED,
                from_visibility=from_visibility,
                to_visibility=IssueRequestAttachmentVisibility.HIDDEN,
                reason_code=None,
                internal_reason=None,
                public_reason=None,
                metadata={},
                created_at=cancelled_at,
            )
        )
        self._db.flush()
        self._db.refresh(attachment)
        return attachment

    def has_submitted_attachments(self, issue_request_id: str) -> bool:
        return (
            self._db.scalar(
                select(IssueRequestAttachment.id).where(
                    IssueRequestAttachment.issue_request_id == issue_request_id,
                    IssueRequestAttachment.status
                    == IssueRequestAttachmentStatus.PENDING_REVIEW,
                )
            )
            is not None
        )

    def count_reviewable_image_attachments(self, issue_request_id: str) -> int:
        return (
            self._db.scalar(
                select(func.count())
                .select_from(IssueRequestAttachment)
                .where(
                    IssueRequestAttachment.issue_request_id == issue_request_id,
                    IssueRequestAttachment.attachment_type
                    == IssueRequestAttachmentType.IMAGE,
                    IssueRequestAttachment.status.in_(
                        [
                            IssueRequestAttachmentStatus.PENDING_REVIEW,
                            IssueRequestAttachmentStatus.APPROVED,
                        ]
                    ),
                )
            )
            or 0
        )

    def save_attachment(
        self,
        attachment: IssueRequestAttachment,
    ) -> IssueRequestAttachment:
        self._db.add(attachment)
        self._db.flush()
        self._db.refresh(attachment)
        return attachment

    def save(self, issue_request: IssueRequest) -> IssueRequest:
        self._db.add(issue_request)
        self._db.flush()
        self._db.refresh(issue_request)
        return issue_request

    def tombstone_request(
        self,
        *,
        issue_request: IssueRequest,
        actor_user_id: str,
        actor_role: str,
        reason: IssueRequestTombstoneReason,
        tombstoned_at: datetime,
    ) -> None:
        self._db.execute(
            update(IssueRequest)
            .where(IssueRequest.possible_duplicate_issue_request_id == issue_request.id)
            .values(
                possible_duplicate_issue_request_id=None,
                duplicate_check_status=DuplicateCheckStatus.NOT_CHECKED.value,
            )
        )
        self._db.execute(
            update(IssueRequest)
            .where(
                IssueRequest.pending_possible_duplicate_issue_request_id
                == issue_request.id
            )
            .values(
                pending_possible_duplicate_issue_request_id=None,
                pending_duplicate_check_status=DuplicateCheckStatus.NOT_CHECKED.value,
            )
        )
        issue_request.retention_status = IssueRequestRetentionStatus.TOMBSTONED
        issue_request.tombstoned_at = tombstoned_at
        issue_request.tombstoned_by_user_id = actor_user_id
        issue_request.tombstone_actor_role = actor_role
        issue_request.tombstone_reason = reason
        self._db.add(issue_request)
        self._db.flush()


def _normalize_scope_text(value: object) -> str:
    return str(value or "").strip().lower()
