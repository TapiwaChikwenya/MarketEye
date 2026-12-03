"""Decimal marks for a virtual holding.

Cost and market value stay in cents. A quote of zero is a real price. A
missing quote does not drop the lot from the book.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

CENTS = Decimal("0.01")
PERCENT = Decimal("0.0001")


def position_cost_basis(quantity: Decimal, average_cost_basis: Decimal) -> Decimal:
    """Cents of cost for a new lot. Callers reject a non-positive quantity."""
    return (Decimal(quantity) * Decimal(average_cost_basis)).quantize(CENTS, rounding=ROUND_HALF_UP)


def mark_holding(
    *,
    quantity: Decimal,
    total_cost_basis: Decimal,
    quote: Decimal | None,
    previous_value: Decimal | None,
) -> tuple[Decimal | None, Decimal, Decimal, Decimal]:
    """Return ``(price, current_value, pnl, pnl_percent)``.

    ``quote is None`` means there is no print. The lot stays at its last
    mark, or at cost when it has never been quoted, so the book does not
    shrink and a missing feed is not reported as a total loss.

    A quote of ``0`` is kept. The position is worth nothing and the loss
    stays on the portfolio total.
    """
    cost = Decimal(total_cost_basis or 0).quantize(CENTS, rounding=ROUND_HALF_UP)
    qty = Decimal(quantity or 0)
    price: Decimal | None
    if quote is None:
        price = None
        value = cost if previous_value is None else Decimal(previous_value)
    else:
        price = Decimal(quote)
        value = price * qty
    value = Decimal(value).quantize(CENTS, rounding=ROUND_HALF_UP)
    pnl = (value - cost).quantize(CENTS, rounding=ROUND_HALF_UP)
    if cost > 0:
        percent = (pnl / cost * Decimal(100)).quantize(PERCENT, rounding=ROUND_HALF_UP)
    else:
        percent = Decimal(0)
    return price, value, pnl, percent
