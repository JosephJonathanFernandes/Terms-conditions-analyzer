"""Rate limiting tests - test the middleware logic directly."""

import asyncio
import time

from starlette.requests import Request
from starlette.responses import Response

from app.middleware.rate_limiting import RateLimitingMiddleware
from app.config import settings


def test_window_allows_under_limit():
    mw = RateLimitingMiddleware(None)
    key = "test:user"
    limit = 5
    for i in range(limit):
        allowed, remaining, reset = mw._check(key, limit)
        assert allowed is True
        assert remaining == limit - i - 1


def test_window_blocks_at_limit():
    mw = RateLimitingMiddleware(None)
    key = "test:user2"
    limit = 3
    for i in range(limit):
        allowed, _, _ = mw._check(key, limit)
        assert allowed is True
    allowed, remaining, reset = mw._check(key, limit)
    assert allowed is False
    assert remaining == 0
    assert reset > time.time()


def test_window_resets_after_expiry():
    mw = RateLimitingMiddleware(None)
    key = "test:user3"
    limit = 1
    allowed, _, _ = mw._check(key, limit)
    assert allowed is True
    # Manually expire the window.
    with mw._lock:
        mw._buckets[key].reset_at = time.time() - 1
    allowed, _, _ = mw._check(key, limit)
    assert allowed is True


def test_rate_limit_headers_present(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert "X-RateLimit-Limit" in res.headers
    assert "X-RateLimit-Remaining" in res.headers


def test_options_preflight_bypasses_rate_limit():
    mw = RateLimitingMiddleware(None)
    request = Request(
        {
            "type": "http",
            "method": "OPTIONS",
            "path": "/api/analyze",
            "headers": [],
            "client": ("127.0.0.1", 1234),
            "query_string": b"",
        }
    )
    called = {"value": False}

    async def call_next(_request):
        called["value"] = True
        return Response(status_code=204)

    response = asyncio.run(mw.dispatch(request, call_next))

    assert called["value"] is True
    assert response.status_code == 204
    assert "X-RateLimit-Limit" not in response.headers


def _request(method: str, path: str, client: tuple[str, int] = ("127.0.0.1", 1234)) -> Request:
    return Request(
        {
            "type": "http",
            "method": method,
            "path": path,
            "headers": [],
            "client": client,
            "query_string": b"",
        }
    )


def test_rate_limit_buckets_are_isolated_per_category():
    mw = RateLimitingMiddleware(None)

    async def call_next(_request):
        return Response(status_code=200)

    ingest_limit = settings.rate_limit_ingest
    for _ in range(ingest_limit):
        response = asyncio.run(mw.dispatch(_request("POST", "/api/ingest/url"), call_next))
        assert response.status_code == 200

    blocked = asyncio.run(mw.dispatch(_request("POST", "/api/ingest/url"), call_next))
    assert blocked.status_code == 429

    # Exhausting ingest must not block other categories for the same client.
    analyze = asyncio.run(mw.dispatch(_request("POST", "/api/analyze"), call_next))
    assert analyze.status_code == 200
    assert analyze.headers["X-RateLimit-Limit"] == str(settings.rate_limit_analyze)

    history = asyncio.run(mw.dispatch(_request("GET", "/api/history"), call_next))
    assert history.status_code == 200
    assert history.headers["X-RateLimit-Limit"] == str(settings.rate_limit_default)

    health = asyncio.run(mw.dispatch(_request("GET", "/health"), call_next))
    assert health.status_code == 200
    assert health.headers["X-RateLimit-Limit"] == str(settings.rate_limit_health)

    # A different client still has its own ingest quota.
    other = asyncio.run(
        mw.dispatch(_request("POST", "/api/ingest/url", ("10.0.0.2", 4321)), call_next)
    )
    assert other.status_code == 200
