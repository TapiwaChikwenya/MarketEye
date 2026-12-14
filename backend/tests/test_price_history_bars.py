"""Daily history must not turn a missing print into a $0 candle."""

from datetime import date, datetime, timezone

from app.models.asset import AssetType
from app.services.price_history_utils import finite_price, points_to_rows


def _bar(**overrides):
    point = {
        "timestamp": "2026-03-01T00:00:00+00:00",
        "open": 150.0,
        "high": 155.0,
        "low": 149.0,
        "close": 153.0,
        "volume": 10,
    }
    point.update(overrides)
    return point


def test_missing_close_is_skipped_and_the_next_bar_is_kept():
    rows = points_to_rows(
        "AAPL",
        AssetType.STOCK,
        [
            _bar(close=None),
            _bar(timestamp="2026-03-02", close=157.0),
        ],
    )
    assert len(rows) == 1
    assert rows[0]["date"] == date(2026, 3, 2)
    assert float(rows[0]["close"]) == 157.0


def test_blank_and_non_finite_ohlc_are_not_stored_as_zero():
    rows = points_to_rows(
        "AAPL",
        AssetType.STOCK,
        [
            _bar(open=""),
            _bar(timestamp="2026-03-02", high="nan"),
            _bar(timestamp="2026-03-03", low="inf"),
            _bar(timestamp="2026-03-04", close="not-a-price"),
        ],
    )
    assert rows == []
    assert finite_price(None) is None
    assert finite_price(0) == 0


def test_a_bad_timestamp_does_not_drop_later_bars():
    rows = points_to_rows(
        "msft",
        AssetType.STOCK,
        [
            _bar(timestamp=True),
            _bar(timestamp={"day": 1}),
            _bar(timestamp="not-a-date"),
            _bar(timestamp=1_704_067_200, close=10),  # 2024-01-01 UTC
            _bar(timestamp="2026-03-05T00:00:00Z", close=11),
        ],
    )
    assert [row["date"] for row in rows] == [
        datetime.fromtimestamp(1_704_067_200, tz=timezone.utc).date(),
        date(2026, 3, 5),
    ]
    assert rows[0]["symbol"] == "MSFT"
    assert float(rows[1]["close"]) == 11
