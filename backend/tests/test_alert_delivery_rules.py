"""Pure rules for alert delivery. No database."""
from datetime import datetime, time, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.v1.alerts import (
    _IMPLEMENTED_CONDITIONS,
    _coerce_asset_type,
    exceeds_alert_cap,
    require_positive_threshold,
)
from app.models.alert import ConditionType, RepeatBehavior
from app.models.asset import AssetType
from app.workers.alerts import (
    UNLIMITED_COOLDOWN,
    condition_is_met,
    in_quiet_hours,
    _repeat_behavior_blocks_retrigger,
)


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


def test_zero_length_quiet_window_does_not_suppress():
    assert in_quiet_hours(time(1, 0), time(1, 0), time(1, 0)) is False
    assert in_quiet_hours(None, time(8, 0), time(1, 0)) is False


def test_only_price_conditions_are_accepted():
    assert ConditionType.PRICE_ABOVE in _IMPLEMENTED_CONDITIONS
    assert ConditionType.PERCENT_CHANGE_DOWN in _IMPLEMENTED_CONDITIONS
    assert ConditionType.VOLUME_ABOVE not in _IMPLEMENTED_CONDITIONS
    assert ConditionType.PORTFOLIO_VALUE_UP not in _IMPLEMENTED_CONDITIONS


def test_non_positive_threshold_is_rejected_and_does_not_match():
    require_positive_threshold(Decimal("1.25"))
    with pytest.raises(HTTPException) as exc:
        require_positive_threshold(Decimal("-5"))
    assert exc.value.status_code == 400
    with pytest.raises(HTTPException):
        require_positive_threshold(0)
    assert condition_is_met(
        ConditionType.PERCENT_CHANGE_DOWN,
        current_price=Decimal("10"),
        change_percent=Decimal("4"),
        threshold=Decimal("-5"),
    ) is False
    assert condition_is_met(
        ConditionType.PERCENT_CHANGE_DOWN,
        current_price=Decimal("10"),
        change_percent=Decimal("-6"),
        threshold=Decimal("5"),
    ) is True
    assert condition_is_met(
        ConditionType.PERCENT_CHANGE_UP,
        current_price=Decimal("10"),
        change_percent=Decimal("4"),
        threshold=Decimal("5"),
    ) is False


def test_unlimited_repeat_waits_fifteen_minutes():
    recent = SimpleNamespace(
        last_triggered_at=datetime.utcnow() - timedelta(minutes=5),
        repeat_behavior=RepeatBehavior.UNLIMITED,
    )
    cooled = SimpleNamespace(
        last_triggered_at=datetime.utcnow() - UNLIMITED_COOLDOWN - timedelta(seconds=1),
        repeat_behavior=RepeatBehavior.UNLIMITED,
    )
    assert _repeat_behavior_blocks_retrigger(recent) is True
    assert _repeat_behavior_blocks_retrigger(cooled) is False


def test_alert_cap_counts_every_rule():
    assert exceeds_alert_cap(100, 100) is True
    assert exceeds_alert_cap(99, 100) is False


def test_asset_type_coercion_accepts_ui_labels():
    assert _coerce_asset_type("STOCK") is AssetType.STOCK
    assert _coerce_asset_type("mutual fund") is AssetType.MUTUAL_FUND
    assert _coerce_asset_type(None) is AssetType.STOCK
    assert _coerce_asset_type("not-a-type") is AssetType.STOCK
