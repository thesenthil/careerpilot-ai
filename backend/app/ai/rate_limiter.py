"""Per-user sliding-window AI rate limiter (Redis-backed with in-memory fallback)."""

import time
import uuid
from collections import defaultdict, deque

import redis.asyncio as aioredis

from app.core.exceptions import RateLimitError


class AIRateLimiter:
    """Enforces per-user requests-per-minute caps across AI and execution endpoints."""

    def __init__(
        self,
        *,
        redis_url: str,
        max_per_minute: int,
        key_prefix: str = "cp:ai_rl",
        limit_label: str = "AI request",
    ) -> None:
        self._redis_url = redis_url
        self._max_per_minute = max(1, max_per_minute)
        self._key_prefix = key_prefix
        self._limit_label = limit_label
        self._local_windows: dict[str, deque[float]] = defaultdict(deque)

    async def check_and_consume(self, user_id: uuid.UUID) -> None:
        """Consume one request token or raise RateLimitError (HTTP 429)."""
        key = f"{self._key_prefix}:{user_id}"
        if self._redis_url and not self._redis_url.startswith("memory://"):
            try:
                client = aioredis.from_url(
                    self._redis_url,
                    socket_connect_timeout=0.5,
                    socket_timeout=0.5,
                )
                try:
                    count = await client.incr(key)
                    if count == 1:
                        await client.expire(key, 60)
                    if count > self._max_per_minute:
                        raise RateLimitError(
                            f"{self._limit_label} limit reached ({self._max_per_minute}/min). "
                            "Please wait before trying again."
                        )
                    return
                finally:
                    await client.aclose()
            except RateLimitError:
                raise
            except Exception:
                # Fall back gracefully to local process window if Redis is offline
                pass

        now = time.monotonic()
        window = self._local_windows[str(user_id)]
        while window and now - window[0] >= 60.0:
            window.popleft()
        if len(window) >= self._max_per_minute:
            raise RateLimitError(
                f"{self._limit_label} limit reached ({self._max_per_minute}/min). "
                "Please wait before trying again."
            )
        window.append(now)
