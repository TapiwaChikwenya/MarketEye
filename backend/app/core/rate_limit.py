"""In-process API rate limit.

``RATE_LIMIT_PER_MINUTE`` and ``RATE_LIMIT_PER_HOUR`` used to be read by
nothing, so a client could hammer login and forgot-password without bound.
Each API process keeps its own window. That matches a single uvicorn worker.
Extra workers each get their own budget; this does not use Redis, because a
Redis outage must not take the API down with it.

The client key is the TCP peer. ``TRUST_PROXY`` may instead use the
``X-Real-IP`` header nginx sets to ``$remote_addr``. The left-most
``X-Forwarded-For`` value is chosen by the caller, so it is never the key.
"""

from __future__ import annotations

import ipaddress
import threading
import time
from typing import Mapping

from app.core.config import settings

_EXEMPT_PATHS = frozenset({"/", "/health", "/docs", "/redoc", "/openapi.json"})


class SlidingWindowLimiter:
    """Fixed memory: one timestamp list per key, pruned to the last hour."""

    def __init__(self) -> None:
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def allow(
        self,
        key: str,
        *,
        now: float | None = None,
        per_minute: int,
        per_hour: int,
    ) -> bool:
        if per_minute < 1 or per_hour < 1:
            return False
        moment = time.monotonic() if now is None else now
        hour_ago = moment - 3600.0
        minute_ago = moment - 60.0
        with self._lock:
            hits = [stamp for stamp in self._hits.get(key, []) if stamp >= hour_ago]
            minute_count = sum(1 for stamp in hits if stamp >= minute_ago)
            if minute_count >= per_minute or len(hits) >= per_hour:
                self._hits[key] = hits
                return False
            hits.append(moment)
            self._hits[key] = hits
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = SlidingWindowLimiter()


def _valid_ip(value: str) -> str:
    text = value.strip()
    if not text or any(ch.isspace() for ch in text):
        return ""
    try:
        return str(ipaddress.ip_address(text))
    except ValueError:
        return ""


def client_key(headers: Mapping[str, str], peer: str | None, *, trust_proxy: bool) -> str:
    """Identity for the window. Peer host unless the proxy header is trusted."""
    if trust_proxy:
        real = _valid_ip(headers.get("x-real-ip", ""))
        if real:
            return real
    host = (peer or "").strip()
    return host or "unknown"


def request_allowed(path: str, method: str, headers: Mapping[str, str], peer: str | None) -> bool:
    if method == "OPTIONS" or path in _EXEMPT_PATHS or not path.startswith("/api/"):
        return True
    return limiter.allow(
        client_key(headers, peer, trust_proxy=bool(settings.TRUST_PROXY)),
        per_minute=int(settings.RATE_LIMIT_PER_MINUTE),
        per_hour=int(settings.RATE_LIMIT_PER_HOUR),
    )
