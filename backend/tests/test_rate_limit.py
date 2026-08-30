import unittest
from unittest.mock import Mock, patch

from crox.core.config import Settings
from crox.core.rate_limit import (
    NoopRateLimiter,
    UpstashRedisRateLimiter,
    create_rate_limiter,
)


class RateLimitTest(unittest.TestCase):
    def test_factory_uses_noop_without_upstash_credentials(self) -> None:
        settings = Settings(
            upstash_redis_rest_url=None,
            upstash_redis_rest_token=None,
        )

        self.assertIsInstance(create_rate_limiter(settings), NoopRateLimiter)

    def test_factory_uses_upstash_with_crox_upstash_credentials(self) -> None:
        settings = Settings(
            upstash_redis_rest_url="https://redis.test",
            upstash_redis_rest_token="secret",
        )

        self.assertIsInstance(create_rate_limiter(settings), UpstashRedisRateLimiter)

    def test_upstash_limiter_sets_expiry_for_new_counter(self) -> None:
        responses = [
            Mock(status_code=200, json=Mock(return_value={"result": 1})),
            Mock(status_code=200, json=Mock(return_value={"result": 1})),
        ]
        for response in responses:
            response.raise_for_status = Mock()

        with patch("crox.core.rate_limit.httpx.post", side_effect=responses) as post:
            result = UpstashRedisRateLimiter(
                rest_url="https://redis.test/",
                rest_token="secret",
            ).check(
                key="discussion-comments:user_123",
                limit=30,
                window_seconds=86400,
            )

        self.assertTrue(result.allowed)
        self.assertEqual(result.count, 1)
        self.assertEqual(
            [call.args[0] for call in post.call_args_list],
            [
                "https://redis.test/incr/discussion-comments%3Auser_123",
                "https://redis.test/expire/discussion-comments%3Auser_123/86400",
            ],
        )
        self.assertEqual(
            post.call_args_list[0].kwargs["headers"],
            {"Authorization": "Bearer secret"},
        )

    def test_upstash_limiter_returns_retry_after_when_limit_is_exceeded(self) -> None:
        responses = [
            Mock(status_code=200, json=Mock(return_value={"result": 31})),
            Mock(status_code=200, json=Mock(return_value={"result": 320})),
        ]
        for response in responses:
            response.raise_for_status = Mock()

        with patch("crox.core.rate_limit.httpx.post", side_effect=responses):
            result = UpstashRedisRateLimiter(
                rest_url="https://redis.test",
                rest_token="secret",
            ).check(
                key="discussion-comments:user_123",
                limit=30,
                window_seconds=86400,
            )

        self.assertFalse(result.allowed)
        self.assertEqual(result.count, 31)
        self.assertEqual(result.retry_after_seconds, 320)


if __name__ == "__main__":
    unittest.main()
