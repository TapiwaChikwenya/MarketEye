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


def test_public_market_stats_ok():
    with TestClient(_minimal) as client:
        r = client.get("/api/v1/public/market-stats")
        assert r.status_code == 200
        body = r.json()
        assert "uptime" in body
        assert "total_users" in body


def test_public_history_rejects_unknown_asset_type():
    with TestClient(_minimal) as client:
        r = client.get("/api/v1/public/asset/AAPL/history?asset_type=BOND")
        assert r.status_code == 422


def test_public_price_rejects_unknown_asset_type():
    with TestClient(_minimal) as client:
        r = client.get("/api/v1/public/asset/AAPL/price?asset_type=BOND")
        assert r.status_code == 422


def test_public_asset_history_returns_503_when_provider_fails(monkeypatch):
    async def boom(*_args, **_kwargs):
        raise RuntimeError("provider down")

    monkeypatch.setattr(public.market_data_service, "get_historical_data", boom)
    with TestClient(_minimal) as client:
        r = client.get("/api/v1/public/asset/AAPL/history?asset_type=STOCK")
        assert r.status_code == 503


def test_price_history_unique_key_includes_asset_type():
    from app.models.price_history import PriceHistory

    names = {constraint.name for constraint in PriceHistory.__table__.constraints}
    assert "uq_symbol_asset_type_date" in names
    assert "uq_symbol_date" not in names
