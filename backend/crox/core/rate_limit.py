from dataclasses import dataclass
from typing import Protocol
from urllib.parse import quote

import httpx

from crox.core.config import Settings


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    count: int
    limit: int
    retry_after_seconds: int | None = None


class RateLimiter(Protocol):
    def check(
        self,
        *,
        key: str,
        limit: int,
        window_seconds: int,
    ) -> RateLimitResult: ...


class NoopRateLimiter:
    def check(
        self,
        *,
        key: str,
        limit: int,
        window_seconds: int,
    ) -> RateLimitResult:
        del key, window_seconds
        return RateLimitResult(allowed=True, count=0, limit=limit)


class UpstashRedisRateLimiter:
    def __init__(
        self,
        *,
        rest_url: str,
        rest_token: str,
        timeout_seconds: float = 2.0,
    ) -> None:
        self._rest_url = rest_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {rest_token}"}
        self._timeout_seconds = timeout_seconds

    def check(
        self,
        *,
        key: str,
        limit: int,
        window_seconds: int,
    ) -> RateLimitResult:
        if limit <= 0:
            return RateLimitResult(allowed=False, count=0, limit=limit)

        try:
            count = int(self._command("incr", key))
            if count == 1:
                self._command("expire", key, str(window_seconds))
            retry_after_seconds = None
            if count > limit:
                retry_after_seconds = max(0, int(self._command("ttl", key)))
            return RateLimitResult(
                allowed=count <= limit,
                count=count,
                limit=limit,
                retry_after_seconds=retry_after_seconds,
            )
        except (httpx.HTTPError, TypeError, ValueError, KeyError):
            return RateLimitResult(allowed=True, count=0, limit=limit)

    def _command(self, *parts: str) -> object:
        encoded_parts = [quote(part, safe="") for part in parts]
        url = f"{self._rest_url}/{'/'.join(encoded_parts)}"
        response = httpx.post(
            url,
            headers=self._headers,
            timeout=self._timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        if isinstance(payload, dict) and "result" in payload:
            return payload["result"]
        raise ValueError("Unexpected Upstash Redis REST response.")


def create_rate_limiter(settings: Settings) -> RateLimiter:
    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        return UpstashRedisRateLimiter(
            rest_url=settings.upstash_redis_rest_url,
            rest_token=settings.upstash_redis_rest_token,
        )
    return NoopRateLimiter()
