"""HTTP-level checks for public (unauthenticated) routes (minimal app, no full stack import)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1 import public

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


def test_trending_keeps_the_last_good_cache_when_providers_return_nothing(monkeypatch):
    import asyncio

    public._trending_cache = {"stocks": [{"symbol": "AAPL"}], "crypto": [], "funds": []}
    public._trending_cache_ts = 0.0

    async def empty():
        return {"stocks": [], "crypto": [], "funds": []}

    monkeypatch.setattr(public, "_fetch_trending_data", empty)
    result = asyncio.run(public.get_trending_assets())
    assert result["stocks"][0]["symbol"] == "AAPL"


def test_public_market_stats_ok():
    with TestClient(_minimal) as client:
        r = client.get("/api/v1/public/market-stats")
        assert r.status_code == 200
        body = r.json()
        assert "uptime" in body
        assert "total_users" in body
