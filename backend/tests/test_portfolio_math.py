"""Portfolio lot math that does not need a database."""

from decimal import Decimal

import pytest

from app.services.portfolio_math import adjust_portfolio_cache, validated_holding_cost


def test_holding_cost_uses_cents_and_rejects_bad_lots():
    assert validated_holding_cost(Decimal("0.1"), Decimal("0.1")) == Decimal("0.01")
    assert validated_holding_cost(Decimal("3"), Decimal("0")) == Decimal("0.00")
    with pytest.raises(ValueError, match="Quantity"):
        validated_holding_cost(Decimal("0"), Decimal("10"))
    with pytest.raises(ValueError, match="Quantity"):
        validated_holding_cost(Decimal("-1"), Decimal("10"))
    with pytest.raises(ValueError, match="Average cost"):
        validated_holding_cost(Decimal("1"), Decimal("-0.01"))


def test_add_without_a_price_moves_cost_only():
    class Book:
        total_cost_basis = Decimal("10.00")
        current_value = Decimal("12.00")
        unrealized_pnl = Decimal("2.00")
        unrealized_pnl_percent = Decimal("20")

    book = Book()
    adjust_portfolio_cache(book, cost_delta=Decimal("5.00"), value_delta=None)
    assert book.total_cost_basis == Decimal("15.00")
    assert book.current_value == Decimal("12.00")
    assert book.unrealized_pnl == Decimal("-3.00")
    assert book.unrealized_pnl_percent == Decimal("-20.0000")


def test_remove_priced_lot_reverses_both_sides():
    class Book:
        total_cost_basis = Decimal("15.00")
        current_value = Decimal("18.00")
        unrealized_pnl = Decimal("3.00")
        unrealized_pnl_percent = Decimal("20")

    book = Book()
    adjust_portfolio_cache(
        book,
        cost_delta=Decimal("-5.00"),
        value_delta=Decimal("-6.00"),
    )
    assert book.total_cost_basis == Decimal("10.00")
    assert book.current_value == Decimal("12.00")
    assert book.unrealized_pnl == Decimal("2.00")
    assert book.unrealized_pnl_percent == Decimal("20.0000")
