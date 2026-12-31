"""Guards for the 2026-12-31 scan fixes that do not need the SQLite UUID schema."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1 import public

ROOT = Path(__file__).resolve().parents[1]


def test_market_stats_are_marked_illustrative():
    app = FastAPI()
    app.include_router(public.router, prefix="/api/v1/public")
    with TestClient(app) as client:
        body = client.get("/api/v1/public/market-stats").json()
    assert body["illustrative"] is True


def test_price_worker_does_not_poll_the_whole_catalog():
    source = (ROOT / "app/workers/market_data.py").read_text(encoding="utf-8")
    assert "async def _assets_in_use" in source
    assert "select(Asset))" not in source.split("async def _update_all_asset_prices", 1)[1]


def test_changing_phone_number_clears_phone_verified():
    source = (ROOT / "app/api/v1/users.py").read_text(encoding="utf-8")
    assert "phone_verified = False" in source
