"""Rate limiting middleware.

Supports in-memory (default, single-worker) and Redis-backed (multi-worker)
rate limiting. Falls back gracefully to in-memory if Redis is unavailable.
"""

import time
from threading import Lock
from typing import Callable, Optional

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.status import HTTP_429_TOO_MANY_REQUESTS

from app.config import settings
from app.middleware.errors import _json_response


class _Window:
    __slots__ = ("count", "reset_at")

    def __init__(self, reset_at: float):
        self.count = 0
        self.reset_at = reset_at


class _RedisClient:
    """Lazy Redis client that connects on first use."""

    def __init__(self, url: Optional[str]):
        self.url = url
        self._client: Optional[object] = None
        self._attempted = False

    def _connect(self) -> Optional[object]:
        if self._attempted:
            return self._client
        self._attempted = True
        if not self.url:
            return None
        try:
            import redis as redis_lib

            self._client = redis_lib.Redis.from_url(self.url, decode_responses=True)
            # Test connection
            self._client.ping()
        except Exception:
            self._client = None
        return self._client

    def get(self, key: str) -> Optional[int]:
        client = self._connect()
        if client is None:
            return None
        try:
            val = client.get(key)
            return int(val) if val is not None else None
        except Exception:
            return None

    def incr(self, key: str, ttl: int) -> int:
        client = self._connect()
        if client is None:
            return -1  # signal fallback to in-memory
        try:
            pipe = client.pipeline()
            pipe.incr(key)
            pipe.expire(key, ttl)
            results = pipe.execute()
            return results[0]
        except Exception:
            return -1


class RateLimitingMiddleware(BaseHTTPMiddleware):
    """Fixed-window rate limiter with Redis backend and in-memory fallback.

    Keyed by client IP (+ optional API key header). Returns 429 with
    Retry-After header when the limit is exceeded.
    """

    def __init__(self, app):
        super().__init__(app)
        self._buckets: dict[tuple[str, str], _Window] = {}
        self._lock = Lock()
        self._redis: Optional[_RedisClient] = None
        self._redis_available = False

    def _get_redis(self) -> Optional[_RedisClient]:
        if self._redis is None:
            self._redis = _RedisClient(settings.redis_url)
            # Test connection once
            if self._redis._connect() is not None:
                self._redis_available = True
        return self._redis if self._redis_available else None

    def _client_key(self, request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        ip = forwarded.split(",")[0].strip() if forwarded else request.client.host if request.client else "unknown"
        api_key = request.headers.get("x-api-key", "")
        return f"{ip}:{api_key}"

    def _classify_path(self, path: str) -> tuple[str, int]:
        """Return ``(bucket, limit)`` for a request path.

        Each group gets its own counter, so unrelated traffic (for example a
        history page load) cannot consume the ingest or analyze quota.
        """
        if path.startswith("/api/ingest"):
            return "ingest", settings.rate_limit_ingest
        if path.startswith("/api/analyze"):
            return "analyze", settings.rate_limit_analyze
        if path.startswith("/api/chat"):
            return "chat", settings.rate_limit_chat
        if path in ("/health", "/api/health"):
            return "health", settings.rate_limit_health
        return "default", settings.rate_limit_default

    def _check_redis(self, key: str, limit: int) -> Optional[tuple[bool, int, float]]:
        """Check rate limit using Redis. Returns None if Redis unavailable."""
        redis_client = self._get_redis()
        if redis_client is None:
            return None
        now = time.time()
        window_key = f"rate:{key}:{int(now // 60)}"
        try:
            remaining = redis_client.incr(window_key, 60)
            if remaining == -1:
                return None  # Redis error, fall back to in-memory
            current_count = remaining
            reset_at = (int(now // 60) + 1) * 60
            allowed = current_count <= limit
            remaining_allow = max(limit - current_count, 0)
            return allowed, remaining_allow, reset_at
        except Exception:
            return None

    def _check_memory(self, key: str, limit: int) -> tuple[bool, int, float]:
        """Check rate limit using in-memory fixed window."""
        now = time.time()
        with self._lock:
            window = self._buckets.get(key)
            if window is None or now >= window.reset_at:
                window = _Window(reset_at=now + 60.0)
                self._buckets[key] = window
            if window.count >= limit:
                return False, 0, window.reset_at
            window.count += 1
            return True, limit - window.count, window.reset_at

    def _check(self, key: str, limit: int) -> tuple[bool, int, float]:
        """Check rate limit: try Redis first, fall back to in-memory."""
        result = self._check_redis(key, limit)
        if result is not None:
            return result
        return self._check_memory(key, limit)

    async def dispatch(self, request: Request, call_next) -> Response:
        # CORS preflight requests must never consume quota: charging OPTIONS
        # requests breaks cross-origin clients as soon as the window fills.
        if request.method == "OPTIONS":
            return await call_next(request)

        path = request.url.path
        bucket, limit = self._classify_path(path)
        key = f"{self._client_key(request)}:{bucket}"
        allowed, remaining, reset_at = self._check(key, limit)

        headers = {
            "X-RateLimit-Limit": str(limit),
            "X-RateLimit-Remaining": str(max(remaining, 0)),
            "X-RateLimit-Reset": str(int(reset_at)),
        }

        if not allowed:
            response = _json_response(
                request_id=getattr(request.state, "request_id", ""),
                status_code=HTTP_429_TOO_MANY_REQUESTS,
                code="rate_limited",
                message="Rate limit exceeded. Try again later.",
                details={"retry_after_seconds": max(int(reset_at - time.time()), 1)},
            )
            response.headers.update(headers)
            response.headers["Retry-After"] = str(max(int(reset_at - time.time()), 1))
            return response

        response = await call_next(request)
        response.headers.update(headers)
        return response