"""Exchange-time stamps for equity alerts."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.models.asset import AssetType
from app.services.quote_age import (
    QUOTE_MAX_AGE,
    equity_quote_is_fresh,
    price_level_is_actionable,
    quote_is_fresh,
    quote_time_from_unix,
    stored_quote_time,
    yfinance_quote_time,
)


def test_finnhub_unix_seconds_and_milliseconds():
    seconds = quote_time_from_unix(1_700_000_000)
    millis = quote_time_from_unix(1_700_000_000_000)
    assert seconds == datetime(2023, 11, 14, 22, 13, 20, tzinfo=timezone.utc)
    assert millis == seconds
    assert quote_time_from_unix(0) is None
    assert quote_time_from_unix(None) is None
    assert quote_time_from_unix("nope") is None


def test_yfinance_uses_the_session_that_matches_the_price():
    regular = 1_700_000_000
    post = 1_700_003_600
    info = {
        "regularMarketPrice": 100,
        "regularMarketTime": regular,
        "postMarketPrice": 101,
        "postMarketTime": post,
    }
    assert yfinance_quote_time(info, 100) == quote_time_from_unix(regular)
    assert yfinance_quote_time(info, 101) == quote_time_from_unix(post)
    assert yfinance_quote_time(info, None) is None
    assert yfinance_quote_time({}, 100) is None


def test_equity_row_stores_trade_time_not_the_fetch():
    trade = datetime(2026, 11, 27, 21, 0, tzinfo=timezone.utc)
    payload = {
        "quote_time": trade.isoformat(),
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }
    assert stored_quote_time(payload, AssetType.STOCK) == trade
    assert stored_quote_time(payload, "ETF") == trade
    assert stored_quote_time({"last_updated": payload["last_updated"]}, AssetType.STOCK) is None


def test_crypto_may_store_the_fetch_time():
    fetched = datetime(2026, 11, 28, 15, 0, tzinfo=timezone.utc)
    stamp = stored_quote_time(
        {"last_updated": fetched.isoformat()},
        AssetType.CRYPTO,
    )
    assert stamp == fetched


def test_stale_equity_quote_is_not_actionable():
    now = datetime(2026, 11, 28, 15, 0, tzinfo=timezone.utc)
    fresh = SimpleNamespace(
        asset_type=AssetType.STOCK,
        current_price="150",
        last_updated=now - timedelta(minutes=5),
        symbol="AAPL",
    )
    stale = SimpleNamespace(
        asset_type=AssetType.ETF,
        current_price="400",
        last_updated=now - QUOTE_MAX_AGE - timedelta(seconds=1),
        symbol="SPY",
    )
    undated = SimpleNamespace(
        asset_type="INDEX",
        current_price="5000",
        last_updated=None,
        symbol="SPX",
    )
    coin = SimpleNamespace(
        asset_type=AssetType.CRYPTO,
        current_price="90000",
        last_updated=now - timedelta(hours=5),
        symbol="BTC",
    )
    assert price_level_is_actionable(fresh, now=now) is True
    assert equity_quote_is_fresh(stale, now=now) is False
    assert price_level_is_actionable(stale, now=now) is False
    assert price_level_is_actionable(undated, now=now) is False
    assert price_level_is_actionable(coin, now=now) is True
    assert quote_is_fresh(None, now=now) is False


def test_finnhub_quote_keeps_exchange_time(monkeypatch):
    import app.services.market_data as market_data
    from app.services.market_data import FinnhubProvider

    monkeypatch.setattr(market_data, "_FINNHUB_MIN_INTERVAL", 0)

    class Response:
        def json(self):
            return {"c": 190.5, "d": 1.2, "dp": 0.6, "pc": 189.3, "t": 1_700_000_000}

    monkeypatch.setattr(market_data, "_request_with_retry", lambda *args, **kwargs: Response())
    quote = FinnhubProvider("test-key").fetch_quote_sync("AAPL")
    assert quote["quote_time"] == "2023-11-14T22:13:20+00:00"
    assert quote["last_updated"] == quote["quote_time"]
    assert quote["current_price"] == "190.5"


def test_finnhub_calls_wait_between_requests(monkeypatch):
    import time

    import app.services.market_data as market_data

    monkeypatch.setattr(market_data, "_FINNHUB_MIN_INTERVAL", 0.05)
    market_data._finnhub_next = 0.0
    started = time.monotonic()
    market_data._pace_finnhub()
    market_data._pace_finnhub()
    assert time.monotonic() - started >= 0.05
