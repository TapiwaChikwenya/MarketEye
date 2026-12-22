"""Provider asset types on authenticated search must not 500."""

from app.api.v1.assets import provider_asset_type
from app.models.asset import AssetType


def test_known_provider_types_map_to_enum():
    assert provider_asset_type("STOCK") is AssetType.STOCK
    assert provider_asset_type("etf") is AssetType.ETF
    assert provider_asset_type("mutual-fund") is AssetType.MUTUAL_FUND
    assert provider_asset_type("INDEX") is AssetType.INDEX
    assert provider_asset_type("CRYPTO") is AssetType.CRYPTO


def test_unknown_or_empty_provider_types_are_skipped():
    assert provider_asset_type("warrant") is None
    assert provider_asset_type("") is None
    assert provider_asset_type(None) is None
    assert provider_asset_type("  ") is None
