"""
Shared utilities for price history processing.

Kept separate from workers/market_data.py to avoid Celery import dependency
in tests and the service layer.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from app.models.asset import AssetType


def safe_decimal(value: Any) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0")


def finite_price(value: Any) -> Decimal | None:
    """A real OHLC print. Missing or non-numeric values are not zero."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str) and not value.strip():
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not number.is_finite():
        return None
    return number


def _point_date(ts: Any) -> date | None:
    if isinstance(ts, bool):
        return None
    if isinstance(ts, datetime):
        return ts.date()
    if isinstance(ts, date):
        return ts
    if isinstance(ts, (int, float)):
        seconds = float(ts)
        if seconds > 10_000_000_000:
            seconds = seconds / 1000.0
        try:
            return datetime.fromtimestamp(seconds, tz=timezone.utc).date()
        except (OverflowError, OSError, ValueError):
            return None
    if not isinstance(ts, str):
        return None
    text = ts.strip()
    if not text:
        return None
    try:
        if "T" in text:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def points_to_rows(
    symbol: str, asset_type: AssetType, points: list[dict]
) -> list[dict]:
    """Convert API response points into dicts ready for PriceHistory upsert.

    A bar with a missing open, high, low, or close is skipped. Storing that
    gap as zero draws a fake crash on the chart and poisons later averages.
    One bad timestamp does not drop the rest of the symbol's history.
    """
    rows: list[dict] = []
    seen_dates: set[date] = set()
    for pt in points:
        if not isinstance(pt, dict):
            continue
        d = _point_date(pt.get("timestamp"))
        if d is None or d in seen_dates:
            continue
        open_ = finite_price(pt.get("open"))
        high = finite_price(pt.get("high"))
        low = finite_price(pt.get("low"))
        close = finite_price(pt.get("close"))
        if open_ is None or high is None or low is None or close is None:
            continue
        seen_dates.add(d)

        rows.append({
            "symbol": symbol.upper(),
            "asset_type": asset_type.value,
            "date": d,
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": safe_decimal(pt.get("volume", 0)),
        })
    return rows
