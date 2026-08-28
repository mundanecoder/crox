from datetime import datetime

from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from crox.issue_requests.models import (
    DuplicateCheckStatus,
    IssueRequest,
    IssueRequestStatus,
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
        scope: str,
        location: str,
        latitude: float,
        longitude: float,
        evidence_note: str,
        duplicate_check_status: DuplicateCheckStatus,
        duplicate_filter_bits: str,
        possible_duplicate_issue_request_id: str | None,
    ) -> IssueRequest:
        issue_request = IssueRequest(
            creator_user_id=creator_user_id,
            title=title,
            description=description,
            topic=topic,
            scope=scope,
            location=location,
            latitude=latitude,
            longitude=longitude,
            evidence_note=evidence_note,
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
                .order_by(desc(IssueRequest.created_at))
            )
        )

    def list_review_queue(self) -> list[IssueRequest]:
        return list(
            self._db.scalars(
                select(IssueRequest)
                .where(IssueRequest.status == IssueRequestStatus.SUBMITTED)
                .order_by(desc(IssueRequest.created_at))
            )
        )

    def list_review_queue_page(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        topic: str | None = None,
        scope: str | None = None,
        created_after: datetime | None = None,
        duplicate_check_status: DuplicateCheckStatus | None = None,
    ) -> tuple[list[IssueRequest], int]:
        query = select(IssueRequest).where(
            IssueRequest.status == IssueRequestStatus.SUBMITTED
        )
        count_query = (
            select(func.count())
            .select_from(IssueRequest)
            .where(IssueRequest.status == IssueRequestStatus.SUBMITTED)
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

        normalized_topic = topic.strip().lower() if topic else ""
        if normalized_topic:
            filters.append(func.lower(IssueRequest.topic) == normalized_topic)

        normalized_scope = scope.strip().lower() if scope else ""
        if normalized_scope:
            filters.append(func.lower(IssueRequest.scope) == normalized_scope)

        if created_after is not None:
            filters.append(IssueRequest.created_at >= created_after)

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
    ) -> list[IssueRequest]:
        return list(
            self._db.scalars(
                select(IssueRequest)
                .where(IssueRequest.topic == topic)
                .where(IssueRequest.scope == scope)
                .where(IssueRequest.duplicate_filter_bits.is_not(None))
                .where(
                    IssueRequest.status.in_(
                        [IssueRequestStatus.SUBMITTED, IssueRequestStatus.APPROVED]
                    )
                )
                .order_by(desc(IssueRequest.created_at))
            )
        )

    def get_by_id(self, issue_request_id: str) -> IssueRequest | None:
        return self._db.get(IssueRequest, issue_request_id)

    def save(self, issue_request: IssueRequest) -> IssueRequest:
        self._db.add(issue_request)
        self._db.flush()
        self._db.refresh(issue_request)
        return issue_request
