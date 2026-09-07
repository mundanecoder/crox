import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.schema import CreateSchema, DropSchema

from crox.authz.context import ActorContext
from crox.core.database import Base, create_all_for_tests, normalize_database_url
from crox.issues.models import Issue, IssueComment
from crox.issues.schemas import IssueCommentCreate
from crox.issues.service import IssueService
from crox.participation.models import (
    ActionCategory,
    LedgerEntry,
    LedgerEntryType,
    AllowanceMode,
    ParticipationAccount,
    ParticipationAllowancePolicy,
    ParticipationPolicyVersion,
    ParticipationProfile,
    TrustLevel,
)
from crox.participation.service import ParticipationService
from crox.users.models import PlatformRole, User


POSTGRES_URL = os.getenv("CROX_TEST_POSTGRES_URL")


@unittest.skipUnless(
    POSTGRES_URL and POSTGRES_URL.startswith(("postgres://", "postgresql://")),
    "CROX_TEST_POSTGRES_URL is required for PostgreSQL concurrency tests",
)
class ParticipationPostgresConcurrencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert POSTGRES_URL is not None
        cls.schema = f"crox_test_{uuid4().hex}"
        cls.admin_engine = create_engine(normalize_database_url(POSTGRES_URL))
        with cls.admin_engine.begin() as connection:
            connection.execute(CreateSchema(cls.schema))
        cls.engine = create_engine(
            normalize_database_url(POSTGRES_URL),
            connect_args={"options": f"-csearch_path={cls.schema}"},
        )
        create_all_for_tests(cls.engine)
        cls.sessions = sessionmaker(bind=cls.engine, expire_on_commit=False)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.engine.dispose()
        with cls.admin_engine.begin() as connection:
            connection.execute(DropSchema(cls.schema, cascade=True))
        cls.admin_engine.dispose()

    def test_concurrent_first_access_converges_global_policy_and_user_accounts(self) -> None:
        user_ids = [self._create_user(f"policy-race-{index}") for index in range(2)]
        barrier = Barrier(2)

        def initialize(user_id: str) -> int:
            with self.sessions() as db:
                barrier.wait(timeout=5)
                summary = ParticipationService(db).get_my_summary(user_id=user_id)
                db.commit()
                return summary.allowances[0].available_units

        with ThreadPoolExecutor(max_workers=2) as executor:
            balances = list(executor.map(initialize, user_ids))

        with self.sessions() as db:
            self.assertEqual(balances, [24_000, 24_000])
            self.assertEqual(db.scalar(select(func.count()).select_from(ParticipationPolicyVersion)), 1)
            self.assertEqual(db.scalar(select(func.count()).select_from(ParticipationAllowancePolicy)), 4)
            self.assertEqual(db.scalar(select(func.count()).select_from(ParticipationProfile)), 2)
            self.assertEqual(db.scalar(select(func.count()).select_from(ParticipationAccount)), 2)
            self.assertEqual(db.scalar(select(func.count()).select_from(LedgerEntry)), 2)

    def test_concurrent_same_key_creates_one_comment_and_one_consumption(self) -> None:
        user_id = self._create_user("comment-race")
        with self.sessions() as db:
            issue = Issue(
                creator_user_id=user_id,
                slug=f"comment-race-{uuid4().hex}",
                title="Concurrent comment retry",
                description="The same retry must serialize on PostgreSQL.",
                topic="water",
                scope="Locality",
                location="Hatigaon, Assam",
                evidence_note="",
            )
            db.add(issue)
            db.commit()
            slug = issue.slug

        actor = ActorContext(
            user_id=user_id,
            clerk_user_id="comment-race",
            platform_role=PlatformRole.NORMAL_USER,
        )
        barrier = Barrier(2)

        def create_comment() -> tuple[str, bool, int]:
            with self.sessions() as db:
                barrier.wait(timeout=5)
                result = IssueService(db).create_comment_for_actor(
                    slug=slug,
                    actor=actor,
                    payload=IssueCommentCreate(body="One concurrent request."),
                    idempotency_key="concurrent-comment-key",
                )
                db.commit()
                return result.comment.id, result.replayed, result.allowance.remaining_units

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: create_comment(), range(2)))

        with self.sessions() as db:
            self.assertEqual(len({result[0] for result in results}), 1)
            self.assertEqual(sorted(result[1] for result in results), [False, True])
            self.assertEqual([result[2] for result in results], [5_000, 5_000])
            self.assertEqual(db.scalar(select(func.count()).select_from(IssueComment)), 1)
            self.assertEqual(
                db.scalar(
                    select(func.count()).select_from(LedgerEntry).where(
                        LedgerEntry.entry_type == LedgerEntryType.CONSUME
                    )
                ),
                1,
            )

    def test_distinct_keys_serialize_allowance_and_prevent_enforced_overspend(self) -> None:
        user_id = self._create_user("allowance-race")
        with self.sessions() as db:
            issue = Issue(
                creator_user_id=user_id,
                slug=f"allowance-race-{uuid4().hex}",
                title="Concurrent allowance",
                description="Only one concurrent action has enough allowance.",
                topic="water",
                scope="Locality",
                location="Hatigaon, Assam",
                evidence_note="",
            )
            db.add(issue)
            db.commit()
            slug = issue.slug
            ParticipationService(db).get_my_summary(user_id=user_id)
            account = db.scalar(
                select(ParticipationAccount).where(ParticipationAccount.user_id == user_id)
            )
            policy = db.scalar(
                select(ParticipationAllowancePolicy).where(
                    ParticipationAllowancePolicy.trust_level == TrustLevel.NEW,
                    ParticipationAllowancePolicy.action_category == ActionCategory.COMMENT,
                )
            )
            assert account is not None
            assert policy is not None
            account.base_balance_units = 1_000
            account.replenished_at = datetime.now(UTC) + timedelta(hours=1)
            policy.mode = AllowanceMode.ENFORCE
            db.commit()

        actor = ActorContext(
            user_id=user_id,
            clerk_user_id="allowance-race",
            platform_role=PlatformRole.NORMAL_USER,
        )
        barrier = Barrier(2)

        def create_comment(index: int) -> int:
            with self.sessions() as db:
                barrier.wait(timeout=5)
                try:
                    IssueService(db).create_comment_for_actor(
                        slug=slug,
                        actor=actor,
                        payload=IssueCommentCreate(body=f"Concurrent action {index}."),
                        idempotency_key=f"allowance-race-{index}",
                    )
                    db.commit()
                    return 201
                except HTTPException as error:
                    db.rollback()
                    return error.status_code

        try:
            with ThreadPoolExecutor(max_workers=2) as executor:
                statuses = list(executor.map(create_comment, range(2)))

            with self.sessions() as db:
                self.assertEqual(sorted(statuses), [201, 429])
                self.assertEqual(
                    db.scalar(
                        select(func.count()).select_from(IssueComment).where(
                            IssueComment.issue_id
                            == select(Issue.id).where(Issue.slug == slug).scalar_subquery()
                        )
                    ),
                    1,
                )
                self.assertEqual(
                    db.scalar(
                        select(func.count()).select_from(LedgerEntry).where(
                            LedgerEntry.user_id == user_id,
                            LedgerEntry.entry_type == LedgerEntryType.CONSUME,
                        )
                    ),
                    1,
                )
        finally:
            with self.sessions() as db:
                policy = db.scalar(
                    select(ParticipationAllowancePolicy).where(
                        ParticipationAllowancePolicy.trust_level == TrustLevel.NEW,
                        ParticipationAllowancePolicy.action_category == ActionCategory.COMMENT,
                    )
                )
                assert policy is not None
                policy.mode = AllowanceMode.OBSERVE
                db.commit()

    def _create_user(self, clerk_user_id: str) -> str:
        with self.sessions() as db:
            user = User(
                clerk_user_id=clerk_user_id,
                email=f"{clerk_user_id}@example.com",
                display_name=clerk_user_id,
            )
            db.add(user)
            db.commit()
            return user.id


if __name__ == "__main__":
    unittest.main()
