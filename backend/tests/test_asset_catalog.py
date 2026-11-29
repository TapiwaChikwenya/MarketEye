"""Catalog insert rules. No database."""
from datetime import timezone

from app.api.v1.assets import catalog_rows_to_insert, price_cache_timestamp


def test_catalog_skips_symbols_already_stored_and_normalizes_type():
    rows = catalog_rows_to_insert(
        {"aapl"},
        [
            {"symbol": "AAPL", "name": "Apple", "asset_type": "STOCK", "exchange": "NASDAQ"},
            {"symbol": " msft ", "name": "Microsoft", "asset_type": "stock", "exchange": "NASDAQ"},
            {"symbol": "MSFT", "name": "duplicate", "asset_type": "STOCK"},
            {"symbol": "", "name": "blank", "asset_type": "STOCK"},
            {"symbol": "BTC", "name": "Bitcoin", "asset_type": "not-a-type"},
            {"symbol": "ETH", "name": "   ", "asset_type": "CRYPTO", "exchange": "Binance"},
        ],
    )
    assert rows == [
        {
            "symbol": "MSFT",
            "name": "Microsoft",
            "asset_type": "STOCK",
            "exchange": "NASDAQ",
        },
        {
            "symbol": "BTC",
            "name": "Bitcoin",
            "asset_type": "STOCK",
            "exchange": None,
        },
        {
            "symbol": "ETH",
            "name": "ETH",
            "asset_type": "CRYPTO",
            "exchange": "Binance",
        },
    ]


def test_price_cache_timestamp_is_timezone_aware():
    stamp = price_cache_timestamp()
    assert stamp.tzinfo is not None
    assert stamp.utcoffset() == timezone.utc.utcoffset(stamp)
