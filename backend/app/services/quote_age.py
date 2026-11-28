"""Exchange time for a quote, separate from when we fetched it.

Finnhub's free ``/quote`` keeps returning the last regular-session print after
the close, and the ``t`` field is that print's time. Stamping ``last_updated``
with the fetch clock makes a one-minute poller look fresh all night, so a
price alert fires on yesterday's close. Crypto trades all night, and a mutual
fund's mark is a daily NAV, so those do not use this gate.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

QUOTE_MAX_AGE = timedelta(minutes=30)
EQUITY_TYPES = frozenset({"STOCK", "ETF", "INDEX"})
_ALWAYS_FRESH_TYPES = frozenset({"CRYPTO", "MUTUAL_FUND"})


def _as_utc(stamp: datetime) -> datetime:
    if stamp.tzinfo is None:
        return stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc)


def quote_time_from_unix(value: Any) -> datetime | None:
    """Parse a provider unix timestamp. Milliseconds are accepted. Non-positive is missing."""
    if value is None or value == "":
        return None
    try:
        ts = float(value)
    except (TypeError, ValueError):
        return None
    if ts <= 0:
        return None
    if ts > 10_000_000_000:
        ts = ts / 1000.0
    try:
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def parse_quote_time(value: Any) -> datetime | None:
    """Parse an ISO string, a datetime, or a unix timestamp. Unknown shapes are missing."""
    if isinstance(value, datetime):
        return _as_utc(value)
    if isinstance(value, (int, float)):
        return quote_time_from_unix(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        numeric = text.replace(".", "", 1)
        if numeric.isdigit():
            return quote_time_from_unix(text)
        try:
            stamp = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
        return _as_utc(stamp)
    return None


def yfinance_quote_time(info: dict[str, Any], current_price: Any) -> datetime | None:
    """Time of the print yfinance actually returned.

    ``regularMarketTime`` is the session close once the bell rings. If the
    price matches the pre- or post-market print, use that session's clock so
    an extended-hours trade is not labeled as this morning's open.
    """
    if current_price is None:
        return None

    def near(left: Any, right: Any) -> bool:
        try:
            a = float(left)
            b = float(right)
        except (TypeError, ValueError):
            return False
        return abs(a - b) <= max(0.01, abs(b) * 1e-4)

    post = info.get("postMarketPrice")
    pre = info.get("preMarketPrice")
    if post is not None and near(current_price, post):
        found = quote_time_from_unix(info.get("postMarketTime"))
        if found is not None:
            return found
    if pre is not None and near(current_price, pre):
        found = quote_time_from_unix(info.get("preMarketTime"))
        if found is not None:
            return found
    return quote_time_from_unix(info.get("regularMarketTime"))


def quote_is_fresh(last_updated: Any, now: datetime | None = None) -> bool:
    """True when ``last_updated`` is within QUOTE_MAX_AGE of ``now``.

    Missing timestamps are stale. A stamp a couple of minutes in the future is
    clock skew, not a quote from next week.
    """
    stamp = parse_quote_time(last_updated)
    if stamp is None:
        return False
    moment = _as_utc(now or datetime.now(timezone.utc))
    age = moment - stamp
    if age < timedelta(0):
        return age >= timedelta(minutes=-2)
    return age <= QUOTE_MAX_AGE


def asset_type_value(asset_type: Any) -> str:
    if asset_type is None:
        return ""
    value = getattr(asset_type, "value", None)
    if isinstance(value, str):
        return value
    return str(asset_type)


def equity_quote_is_fresh(asset: Any, now: datetime | None = None) -> bool:
    """Stocks, ETFs, and indexes need a recent exchange timestamp.

    Crypto and mutual funds are not held to the equity clock.
    """
    kind = asset_type_value(getattr(asset, "asset_type", None))
    if kind not in EQUITY_TYPES:
        return True
    return quote_is_fresh(getattr(asset, "last_updated", None), now=now)


def price_level_is_actionable(asset: Any, now: datetime | None = None) -> bool:
    """A price or percent rule can fire only on a price we are willing to trust."""
    if asset is None or not getattr(asset, "current_price", None):
        return False
    return equity_quote_is_fresh(asset, now=now)


def stored_quote_time(price_data: dict[str, Any] | None, asset_type: Any) -> datetime | None:
    """Value for ``assets.last_updated``.

    Equities store the provider's trade time and nothing else. A successful
    poll of an undated print does not make the row fresh. Crypto and funds
    may store the fetch time: those markets are not the equity session clock.
    """
    payload = price_data or {}
    explicit = parse_quote_time(payload.get("quote_time"))
    if explicit is not None:
        return explicit
    kind = asset_type_value(asset_type)
    if kind in _ALWAYS_FRESH_TYPES:
        fetched = parse_quote_time(payload.get("last_updated"))
        return fetched or datetime.now(timezone.utc)
    return None
