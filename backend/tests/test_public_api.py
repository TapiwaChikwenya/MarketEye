"""HTTP-level checks for public (unauthenticated) routes (minimal app, no full stack import)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1 import public
from app.api.v1.public import accumulate_market_change

_minimal = FastAPI()
_minimal.include_router(public.router, prefix="/api/v1/public", tags=["Public"])


def test_public_search_requires_query():
    with TestClient(_minimal) as client:
        r = client.get("/api/v1/public/search")
        assert r.status_code == 422


def test_public_search_rejects_empty_query_string():
    with TestClient(_minimal) as client:
        r = client.get("/api/v1/public/search?q=")
        assert r.status_code == 422


def test_trending_summary_ignores_non_finite_and_keeps_a_real_zero():
    total, count, gainers, losers = accumulate_market_change(0.0, 0, 0, 0, float("nan"))
    assert (total, count, gainers, losers) == (0.0, 0, 0, 0)
    total, count, gainers, losers = accumulate_market_change(1.0, 1, 1, 0, "0")
    assert count == 2
    assert gainers == 1
    assert losers == 0
    assert total == 1.0
    total, count, gainers, losers = accumulate_market_change(total, count, gainers, losers, "nope")
    assert count == 2
    total, count, gainers, losers = accumulate_market_change(total, count, gainers, losers, "-1.5")
    assert losers == 1
    assert count == 3


def test_public_market_stats_ok():
    with TestClient(_minimal) as client:
        r = client.get("/api/v1/public/market-stats")
        assert r.status_code == 200
        body = r.json()
        assert "uptime" in body
        assert "total_users" in body
