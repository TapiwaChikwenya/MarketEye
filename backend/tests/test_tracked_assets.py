"""Tracked-asset input must not silently store a crypto ticker as a stock."""

import pytest
from fastapi import HTTPException

from app.api.v1.tracked import (
    normalize_tracked_symbol,
    parse_tracked_asset_type,
    tracked_input_or_422,
)
from app.models.asset import AssetType


def test_known_asset_types_and_mutual_fund_label():
    assert parse_tracked_asset_type("crypto") is AssetType.CRYPTO
    assert parse_tracked_asset_type("mutual fund") is AssetType.MUTUAL_FUND
    assert parse_tracked_asset_type("MUTUAL-FUND") is AssetType.MUTUAL_FUND
    assert parse_tracked_asset_type("INDEX") is AssetType.INDEX


def test_unknown_asset_type_is_rejected():
    with pytest.raises(HTTPException) as raised:
        tracked_input_or_422("BTC", "cryptocurrency")
    assert raised.value.status_code == 422


def test_symbol_is_normalized_and_blank_is_rejected():
    assert normalize_tracked_symbol(" brk.b ") == "BRK.B"
    with pytest.raises(HTTPException) as raised:
        tracked_input_or_422("   ", "STOCK")
    assert raised.value.status_code == 422
    with pytest.raises(HTTPException):
        tracked_input_or_422("NOT A TICKER", "STOCK")
