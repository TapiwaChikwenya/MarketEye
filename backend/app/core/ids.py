"""Parse UUID path and token identifiers without leaking database errors."""

from __future__ import annotations

import uuid

from fastapi import HTTPException


def parse_uuid_or_404(value: str | None, detail: str = "Not found") -> uuid.UUID:
    """Return a UUID or raise 404.

    Postgres UUID columns raise DataError on a non-UUID string, which FastAPI
    turns into HTTP 500. Callers should treat a malformed id as missing.
    """
    if value is None or str(value).strip() == "":
        raise HTTPException(status_code=404, detail=detail)
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(status_code=404, detail=detail) from None


def parse_uuid_or_401(value: str | None) -> uuid.UUID:
    """Return a UUID or raise 401 for a malformed token subject."""
    if value is None or str(value).strip() == "":
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
