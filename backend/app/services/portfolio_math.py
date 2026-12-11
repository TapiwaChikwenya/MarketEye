"""Pure portfolio lot math. No database and no HTTP."""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

_MONEY = Decimal("0.01")
_PERCENT = Decimal("0.0001")


def _money(value: Any) -> Decimal:
    if value is None:
        return Decimal("0")
    return Decimal(value)


def validated_holding_cost(quantity: Decimal, average_cost_basis: Decimal) -> Decimal:
    """Cost of one lot, in cents.

    Quantity must be positive. A zero average cost is a gifted lot. A negative
    cost would invert P&L. Float multiplication is not used: ``0.1 * 0.1`` is
    not a clean cent.
    """
    shares = Decimal(quantity)
    price = Decimal(average_cost_basis)
    if shares <= 0:
        raise ValueError("Quantity must be greater than zero")
    if price < 0:
        raise ValueError("Average cost cannot be negative")
    return (shares * price).quantize(_MONEY, rounding=ROUND_HALF_UP)


def adjust_portfolio_cache(
    portfolio: Any,
    *,
    cost_delta: Decimal,
    value_delta: Decimal | None,
) -> None:
    """Move cached portfolio totals by one lot.

    ``value_delta is None`` leaves the mark unchanged (the lot has no price
    yet). Cost still moves, so the header matches the holdings list before
    the next price pass.
    """
    cost = (_money(portfolio.total_cost_basis) + _money(cost_delta)).quantize(
        _MONEY, rounding=ROUND_HALF_UP
    )
    value = _money(portfolio.current_value)
    if value_delta is not None:
        value = (value + _money(value_delta)).quantize(_MONEY, rounding=ROUND_HALF_UP)
    pnl = (value - cost).quantize(_MONEY, rounding=ROUND_HALF_UP)
    portfolio.total_cost_basis = cost
    portfolio.current_value = value
    portfolio.unrealized_pnl = pnl
    if cost > 0:
        portfolio.unrealized_pnl_percent = ((pnl / cost) * 100).quantize(
            _PERCENT, rounding=ROUND_HALF_UP
        )
    else:
        portfolio.unrealized_pnl_percent = Decimal("0")
