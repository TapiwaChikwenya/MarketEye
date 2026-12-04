"""Pure rules for alert delivery. No database."""
from datetime import datetime, time, timezone
from decimal import Decimal

from app.api.v1.alerts import _coerce_asset_type, _IMPLEMENTED_CONDITIONS
from app.models.alert import ConditionType
from app.models.asset import AssetType
from app.workers.alerts import clock_in_zone, in_quiet_hours
from app.workers.portfolio import pnl_percent


def test_overnight_quiet_hours_cover_both_sides_of_midnight():
    start = time(22, 0)
    end = time(8, 0)
    assert in_quiet_hours(start, end, time(23, 30)) is True
    assert in_quiet_hours(start, end, time(7, 15)) is True
    assert in_quiet_hours(start, end, time(12, 0)) is False
    assert in_quiet_hours(start, end, time(22, 0)) is True
    assert in_quiet_hours(start, end, time(8, 0)) is True


def test_same_day_quiet_hours_do_not_wrap():
    start = time(9, 0)
    end = time(17, 0)
    assert in_quiet_hours(start, end, time(12, 0)) is True
    assert in_quiet_hours(start, end, time(8, 59)) is False
    assert in_quiet_hours(start, end, time(18, 0)) is False


def test_quiet_hours_follow_the_account_timezone():
    """14:30 UTC is 08:30 in Chicago in December. A 09:00–17:00 window is
    open in Chicago and would be closed if the clock were read as UTC."""
    now = datetime(2026, 12, 4, 14, 30, tzinfo=timezone.utc)
    local = clock_in_zone("America/Chicago", now)
    assert local == time(8, 30)
    window = (time(9, 0), time(17, 0))
    assert in_quiet_hours(*window, local) is False
    assert in_quiet_hours(*window, now.time()) is True
    assert clock_in_zone("Not/AZone", now) == time(14, 30)


def test_zero_cost_basis_clears_pnl_percent():
    assert pnl_percent(Decimal("12.34"), Decimal("0")) == Decimal(0)
    assert pnl_percent(Decimal("-5"), Decimal("-1")) == Decimal(0)
    assert pnl_percent(Decimal("25"), Decimal("100")) == Decimal("25")


def test_zero_length_quiet_window_does_not_suppress():
    assert in_quiet_hours(time(1, 0), time(1, 0), time(1, 0)) is False
    assert in_quiet_hours(None, time(8, 0), time(1, 0)) is False


def test_only_price_conditions_are_accepted():
    assert ConditionType.PRICE_ABOVE in _IMPLEMENTED_CONDITIONS
    assert ConditionType.PERCENT_CHANGE_DOWN in _IMPLEMENTED_CONDITIONS
    assert ConditionType.VOLUME_ABOVE not in _IMPLEMENTED_CONDITIONS
    assert ConditionType.PORTFOLIO_VALUE_UP not in _IMPLEMENTED_CONDITIONS


def test_asset_type_coercion_accepts_ui_labels():
    assert _coerce_asset_type("STOCK") is AssetType.STOCK
    assert _coerce_asset_type("mutual fund") is AssetType.MUTUAL_FUND
    assert _coerce_asset_type(None) is AssetType.STOCK
    assert _coerce_asset_type("not-a-type") is AssetType.STOCK
