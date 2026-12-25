"""UUID path and token parsing must 404/401 instead of 500."""

import uuid

import pytest
from fastapi import HTTPException

from app.core.ids import parse_uuid_or_401, parse_uuid_or_404


def test_parse_uuid_or_404_accepts_canonical_ids():
    value = uuid.uuid4()
    assert parse_uuid_or_404(str(value), "missing") == value


def test_parse_uuid_or_404_rejects_malformed_ids():
    with pytest.raises(HTTPException) as exc:
        parse_uuid_or_404("not-a-uuid", "Alert not found")
    assert exc.value.status_code == 404
    assert exc.value.detail == "Alert not found"


def test_parse_uuid_or_404_rejects_empty_ids():
    with pytest.raises(HTTPException) as exc:
        parse_uuid_or_404("", "Asset not found")
    assert exc.value.status_code == 404


def test_parse_uuid_or_401_rejects_malformed_subject():
    with pytest.raises(HTTPException) as exc:
        parse_uuid_or_401("nope")
    assert exc.value.status_code == 401
