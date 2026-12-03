"""Portfolio marks. No database.

The schema module is loaded by path so this file does not import the
SQLAlchemy models (those need a database driver).
"""
import importlib.util
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.services.portfolio_math import mark_holding, position_cost_basis

_SCHEMA = Path(__file__).resolve().parents[1] / "app" / "schemas" / "portfolio.py"
_spec = importlib.util.spec_from_file_location("portfolio_schema_under_test", _SCHEMA)
_module = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_module)
PortfolioHoldingCreate = _module.PortfolioHoldingCreate


def test_cost_basis_stays_decimal_cents():
    assert position_cost_basis(Decimal("0.1"), Decimal("0.2")) == Decimal("0.02")
    assert position_cost_basis(Decimal("3"), Decimal("10.005")) == Decimal("30.02")


def test_zero_quote_is_a_total_loss_and_stays_on_the_book():
    price, value, pnl, percent = mark_holding(
        quantity=Decimal("10"),
        total_cost_basis=Decimal("100.00"),
        quote=Decimal("0"),
        previous_value=Decimal("110.00"),
    )
    assert price == Decimal("0")
    assert value == Decimal("0.00")
    assert pnl == Decimal("-100.00")
    assert percent == Decimal("-100.0000")


def test_missing_quote_keeps_the_last_mark():
    price, value, pnl, percent = mark_holding(
        quantity=Decimal("2"),
        total_cost_basis=Decimal("50.00"),
        quote=None,
        previous_value=Decimal("80.00"),
    )
    assert price is None
    assert value == Decimal("80.00")
    assert pnl == Decimal("30.00")
    assert percent == Decimal("60.0000")


def test_never_quoted_lot_is_marked_at_cost():
    price, value, pnl, percent = mark_holding(
        quantity=Decimal("1"),
        total_cost_basis=Decimal("40.00"),
        quote=None,
        previous_value=None,
    )
    assert price is None
    assert value == Decimal("40.00")
    assert pnl == Decimal("0.00")
    assert percent == Decimal("0.0000")


def test_create_schema_rejects_a_non_positive_quantity_and_a_negative_cost():
    with pytest.raises(ValidationError):
        PortfolioHoldingCreate(
            asset_id="00000000-0000-0000-0000-000000000001",
            quantity=Decimal("0"),
            average_cost_basis=Decimal("1"),
        )
    with pytest.raises(ValidationError):
        PortfolioHoldingCreate(
            asset_id="00000000-0000-0000-0000-000000000001",
            quantity=Decimal("-1"),
            average_cost_basis=Decimal("1"),
        )
    with pytest.raises(ValidationError):
        PortfolioHoldingCreate(
            asset_id="00000000-0000-0000-0000-000000000001",
            quantity=Decimal("1"),
            average_cost_basis=Decimal("-0.01"),
        )
