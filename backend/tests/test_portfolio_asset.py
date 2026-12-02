"""Holding creates must name a catalog asset. No database."""
import asyncio
import uuid

import pytest
from fastapi import HTTPException

from app.api.v1.portfolio import require_asset


class _Result:
    def __init__(self, row):
        self._row = row

    def scalar_one_or_none(self):
        return self._row


class _Db:
    def __init__(self, row):
        self.row = row
        self.statements = []

    async def execute(self, statement):
        self.statements.append(statement)
        return _Result(self.row)


def test_missing_asset_is_a_404():
    db = _Db(None)
    with pytest.raises(HTTPException) as caught:
        asyncio.run(require_asset(db, uuid.uuid4()))
    assert caught.value.status_code == 404
    assert caught.value.detail == "Asset not found"


def test_known_asset_is_returned():
    asset = object()
    found = asyncio.run(require_asset(_Db(asset), uuid.uuid4()))
    assert found is asset
