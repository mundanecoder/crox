import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from crox.core.database import create_all_for_tests
from crox.participation.models import (
    ActionCategory,
    AllowanceMode,
    LedgerEntry,
    LedgerEntryType,
    ParticipationAccount,
    ParticipationProfile,
    TrustLevel,
)
from crox.participation.policy import AllowancePolicy, ParticipationPolicy
from crox.participation.service import ParticipationService
from crox.users.models import User


NOW = datetime(2026, 9, 1, 12, 0, tzinfo=UTC)


class ParticipationPolicyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = ParticipationPolicy()
        self.comment_policy = AllowancePolicy(
            version="uat-2026-09-v1",
            trust_level=TrustLevel.NEW,
            action_category=ActionCategory.COMMENT,
            mode=AllowanceMode.OBSERVE,
            capacity_units=6_000,
            refill_units=6_000,
            refill_period_seconds=86_400,
            action_cost_units=1_000,
        )

    def test_quote_refills_one_credit_after_four_hours_and_preserves_fraction(self) -> None:
        quote = self.policy.quote(
            policy=self.comment_policy,
            base_balance_units=0,
            replenished_at=NOW,
            now=NOW + timedelta(hours=5),
        )

        self.assertEqual(quote.available_units, 1_250)
        self.assertEqual(quote.replenished_at, NOW + timedelta(hours=5))
        self.assertEqual(quote.next_whole_credit_at, NOW + timedelta(hours=8))

    def test_quote_never_exceeds_capacity_or_mints_after_backward_clock(self) -> None:
        full = self.policy.quote(
            policy=self.comment_policy,
            base_balance_units=5_500,
            replenished_at=NOW,
            now=NOW + timedelta(days=10),
        )
        backward = self.policy.quote(
            policy=self.comment_policy,
            base_balance_units=500,
            replenished_at=NOW,
            now=NOW - timedelta(hours=1),
        )

        self.assertEqual(full.available_units, 6_000)
        self.assertEqual(full.replenished_at, NOW + timedelta(days=10))
        self.assertEqual(full.next_whole_credit_at, None)
        self.assertEqual(backward.available_units, 500)
        self.assertEqual(backward.replenished_at, NOW)

    def test_invalid_enabled_policy_fails_visibly(self) -> None:
        with self.assertRaisesRegex(ValueError, "refill_period_seconds"):
            AllowancePolicy(
                version="broken",
                trust_level=TrustLevel.NEW,
                action_category=ActionCategory.COMMENT,
                mode=AllowanceMode.ENFORCE,
                capacity_units=6_000,
                refill_units=6_000,
                refill_period_seconds=0,
                action_cost_units=1_000,
            )

    def test_quote_uses_integer_time_arithmetic_for_subsecond_elapsed_time(self) -> None:
        quote = self.policy.quote(
            policy=self.comment_policy,
            base_balance_units=0,
            replenished_at=NOW,
            now=NOW + timedelta(hours=4, microseconds=1),
        )

        self.assertEqual(quote.available_units, 1_000)
        self.assertEqual(quote.replenished_at, NOW + timedelta(hours=4))


class ParticipationPersistenceTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self._tmpdir.name) / "participation.db"
        self.engine = create_engine(f"sqlite:///{db_path}")
        create_all_for_tests(self.engine)
        self.db = Session(self.engine)
        self.user = User(clerk_user_id="participant_1", email="one@example.com")
        self.db.add(self.user)
        self.db.flush()

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()
        self._tmpdir.cleanup()

    def test_first_summary_lazily_opens_one_comment_account_and_ledger_entry(self) -> None:
        service = ParticipationService(self.db)

        first = service.get_my_summary(user_id=self.user.id, now=NOW)
        second = service.get_my_summary(user_id=self.user.id, now=NOW)

        self.assertEqual(first.policy_version, "uat-2026-09-v2")
        self.assertEqual(first.trust_level, TrustLevel.NEW)
        self.assertEqual(first.allowances[0].available_units, 24_000)
        self.assertEqual(second.allowances[0].available_units, 24_000)
        self.assertEqual(
            len(list(self.db.scalars(select(ParticipationProfile)))),
            1,
        )
        self.assertEqual(
            len(list(self.db.scalars(select(ParticipationAccount)))),
            1,
        )
        entries = list(self.db.scalars(select(LedgerEntry)))
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].entry_type, LedgerEntryType.OPENING)

    def test_partial_refill_is_materialized_once_and_visible_in_history(self) -> None:
        service = ParticipationService(self.db)
        service.get_my_summary(user_id=self.user.id, now=NOW)
        account = self.db.scalar(select(ParticipationAccount))
        assert account is not None
        account.base_balance_units = 0
        account.replenished_at = NOW
        self.db.flush()

        summary = service.get_my_summary(user_id=self.user.id, now=NOW + timedelta(hours=4))
        history = service.list_my_history(
            user_id=self.user.id,
            action_category=ActionCategory.COMMENT,
            cursor=None,
            start_at=None,
            end_at=None,
            limit=20,
            now=NOW + timedelta(hours=4),
        )

        self.assertEqual(summary.allowances[0].available_units, 4_000)
        self.assertEqual([entry.entry_type for entry in history.items], [
            LedgerEntryType.REPLENISH,
            LedgerEntryType.OPENING,
        ])
        self.assertEqual(history.items[0].amount_units, 4_000)

    def test_restricted_account_remains_capped_at_one_credit(self) -> None:
        service = ParticipationService(self.db)
        service.get_my_summary(user_id=self.user.id, now=NOW)
        profile = self.db.scalar(select(ParticipationProfile))
        account = self.db.scalar(select(ParticipationAccount))
        assert profile is not None
        assert account is not None
        profile.trust_level = TrustLevel.RESTRICTED
        account.base_balance_units = 1_000
        self.db.flush()

        summary = service.get_my_summary(user_id=self.user.id, now=NOW)

        self.assertEqual(summary.trust_level, TrustLevel.RESTRICTED)
        self.assertEqual(summary.allowances[0].available_units, 1_000)
        self.assertEqual(summary.allowances[0].base_capacity_units, 1_000)

    def test_repeated_first_access_converges_to_one_account(self) -> None:
        first = ParticipationService(self.db).get_my_summary(user_id=self.user.id, now=NOW)
        self.db.commit()
        with Session(self.engine) as second_session:
            second = ParticipationService(second_session).get_my_summary(
                user_id=self.user.id, now=NOW
            )
            second_session.commit()

        self.assertEqual(first.allowances[0].available_units, 24_000)
        self.assertEqual(second.allowances[0].available_units, 24_000)
        self.assertEqual(len(list(self.db.scalars(select(ParticipationAccount)))), 1)
        self.assertEqual(len(list(self.db.scalars(select(LedgerEntry)))), 1)

    def test_history_cursor_does_not_skip_entries_with_the_same_timestamp(self) -> None:
        service = ParticipationService(self.db)
        service.get_my_summary(user_id=self.user.id, now=NOW)
        account = self.db.scalar(select(ParticipationAccount))
        assert account is not None
        service._repository.append_ledger(
            LedgerEntry(
                user_id=self.user.id,
                action_category=ActionCategory.COMMENT,
                entry_type=LedgerEntryType.REPLENISH,
                amount_units=0,
                source_type="base",
                policy_version_id=account.policy_version_id,
                balance_after_units=account.base_balance_units,
                correlation_id="same-timestamp",
                metadata_json={},
                created_at=NOW,
            )
        )

        first_page = service.list_my_history(
            user_id=self.user.id,
            action_category=ActionCategory.COMMENT,
            cursor=None,
            start_at=None,
            end_at=None,
            limit=1,
            now=NOW,
        )
        second_page = service.list_my_history(
            user_id=self.user.id,
            action_category=ActionCategory.COMMENT,
            cursor=first_page.next_cursor,
            start_at=None,
            end_at=None,
            limit=1,
            now=NOW,
        )

        self.assertIsNotNone(first_page.next_cursor)
        self.assertNotEqual(first_page.items[0].id, second_page.items[0].id)


if __name__ == "__main__":
    unittest.main()