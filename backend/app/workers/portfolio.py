"""
Celery tasks for portfolio calculations.
"""
import logging
from decimal import Decimal
from datetime import datetime
from app.celery_app import celery_app
from app.db.base import AsyncSessionLocal
from app.models.portfolio import Portfolio, PortfolioHolding
from app.models.asset import Asset
from app.services.portfolio_math import CENTS, mark_holding
from sqlalchemy import select

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.portfolio.update_all_portfolios")
def update_all_portfolios():
    """Update calculations for all portfolios."""
    import asyncio
    asyncio.run(_update_all_portfolios())


async def _update_all_portfolios():
    """Async implementation of update_all_portfolios."""
    async with AsyncSessionLocal() as session:
        try:
            # Get all portfolios
            result = await session.execute(select(Portfolio))
            portfolios = result.scalars().all()

            updated_count = 0
            for portfolio in portfolios:
                try:
                    await _calculate_portfolio_values(portfolio, session)
                    updated_count += 1
                except Exception as e:
                    logger.error(f"Error updating portfolio {portfolio.id}: {e}")
                    continue

            await session.commit()
            logger.info(f"Updated {updated_count}/{len(portfolios)} portfolios")

        except Exception as e:
            logger.error(f"Error in update_all_portfolios: {e}")
            await session.rollback()


async def _calculate_portfolio_values(portfolio: Portfolio, session):
    """Calculate portfolio values and P&L."""
    # Get all holdings
    result = await session.execute(
        select(PortfolioHolding).filter(PortfolioHolding.portfolio_id == portfolio.id)
    )
    holdings = result.scalars().all()

    total_cost_basis = Decimal(0)
    total_current_value = Decimal(0)

    for holding in holdings:
        result = await session.execute(select(Asset).filter(Asset.id == holding.asset_id))
        asset = result.scalar_one_or_none()
        # Numeric 0 is a real quote. Only NULL means "no print".
        quote = None if asset is None or asset.current_price is None else Decimal(asset.current_price)
        price, value, pnl, percent = mark_holding(
            quantity=Decimal(holding.quantity or 0),
            total_cost_basis=Decimal(holding.total_cost_basis or 0),
            quote=quote,
            previous_value=None if holding.current_value is None else Decimal(holding.current_value),
        )
        if price is not None:
            holding.current_price = price
        holding.current_value = value
        holding.unrealized_pnl = pnl
        holding.unrealized_pnl_percent = percent
        total_cost_basis += Decimal(holding.total_cost_basis or 0)
        total_current_value += value

    total_cost_basis = total_cost_basis.quantize(CENTS)
    total_current_value = total_current_value.quantize(CENTS)
    portfolio.total_cost_basis = total_cost_basis
    portfolio.current_value = total_current_value
    portfolio.unrealized_pnl = (total_current_value - total_cost_basis).quantize(CENTS)

    if total_cost_basis > 0:
        portfolio.unrealized_pnl_percent = (
            (portfolio.unrealized_pnl / total_cost_basis) * 100
        )

    portfolio.last_calculated_at = datetime.utcnow()


@celery_app.task(name="app.workers.portfolio.calculate_portfolio")
def calculate_portfolio(portfolio_id: str):
    """Calculate values for a specific portfolio."""
    import asyncio
    asyncio.run(_calculate_portfolio(portfolio_id))


async def _calculate_portfolio(portfolio_id: str):
    """Async implementation of calculate_portfolio."""
    async with AsyncSessionLocal() as session:
        try:
            result = await session.execute(select(Portfolio).filter(Portfolio.id == portfolio_id))
            portfolio = result.scalar_one_or_none()

            if not portfolio:
                logger.warning(f"Portfolio {portfolio_id} not found")
                return

            await _calculate_portfolio_values(portfolio, session)
            await session.commit()

            logger.info(f"Updated portfolio {portfolio_id}")

        except Exception as e:
            logger.error(f"Error calculating portfolio {portfolio_id}: {e}")
            await session.rollback()
