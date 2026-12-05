"""API rate limit and the SQLite compilers the admin tests need."""
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.core.rate_limit import SlidingWindowLimiter, client_key
from app.db.base import Base
from app.main import app


def test_minute_window_blocks_the_next_call():
    limiter = SlidingWindowLimiter()
    assert limiter.allow("a", now=1000.0, per_minute=2, per_hour=10) is True
    assert limiter.allow("a", now=1001.0, per_minute=2, per_hour=10) is True
    assert limiter.allow("a", now=1002.0, per_minute=2, per_hour=10) is False
    assert limiter.allow("b", now=1002.0, per_minute=2, per_hour=10) is True


def test_hour_window_blocks_after_the_minute_has_rolled():
    limiter = SlidingWindowLimiter()
    assert limiter.allow("a", now=0.0, per_minute=10, per_hour=2) is True
    assert limiter.allow("a", now=1.0, per_minute=10, per_hour=2) is True
    assert limiter.allow("a", now=120.0, per_minute=10, per_hour=2) is False


def test_old_hits_leave_the_window():
    limiter = SlidingWindowLimiter()
    assert limiter.allow("a", now=0.0, per_minute=1, per_hour=10) is True
    assert limiter.allow("a", now=30.0, per_minute=1, per_hour=10) is False
    assert limiter.allow("a", now=61.0, per_minute=1, per_hour=10) is True


def test_client_key_ignores_forwarded_for_unless_the_proxy_is_trusted():
    headers = {"x-forwarded-for": "1.2.3.4, 10.0.0.8", "x-real-ip": "198.51.100.10"}
    assert client_key(headers, "10.0.0.8", trust_proxy=False) == "10.0.0.8"
    assert client_key(headers, "10.0.0.8", trust_proxy=True) == "198.51.100.10"


def test_client_key_rejects_a_spoofed_real_ip():
    headers = {"x-real-ip": "1.2.3.4, 8.8.8.8"}
    assert client_key(headers, "10.0.0.8", trust_proxy=True) == "10.0.0.8"


def test_api_rate_limit_returns_429_and_skips_health(monkeypatch):
    from app.core import rate_limit as rate_limit_mod

    tiny = SlidingWindowLimiter()
    monkeypatch.setattr(rate_limit_mod, "limiter", tiny)
    monkeypatch.setattr(settings, "RATE_LIMIT_PER_MINUTE", 1)
    monkeypatch.setattr(settings, "RATE_LIMIT_PER_HOUR", 10)

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        first = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
        second = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert first.status_code == 200
    assert second.status_code == 429
    assert second.headers["retry-after"] == "60"
    assert second.json()["detail"] == "Too many requests"
    # /health must not have consumed the single API slot on its own.
    # The first API call did. A later health check still works.
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200


def test_sqlite_create_all_accepts_uuid_and_jsonb_columns():
    import asyncio

    async def _create() -> None:
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        await engine.dispose()

    asyncio.run(_create())
