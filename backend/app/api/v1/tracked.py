"""
Tracked assets endpoints - persistent user tracking.
"""
import re
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from pydantic import BaseModel
from datetime import datetime
from app.core.deps import get_db, get_current_active_user
from app.models.user import User
from app.models.tracked_asset import TrackedAsset
from app.models.asset import AssetType

router = APIRouter()

_SYMBOL_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-^=]{0,31}$")
_ASSET_TYPES = {
    "STOCK": AssetType.STOCK,
    "CRYPTO": AssetType.CRYPTO,
    "ETF": AssetType.ETF,
    "MUTUAL_FUND": AssetType.MUTUAL_FUND,
    "MUTUALFUND": AssetType.MUTUAL_FUND,
    "INDEX": AssetType.INDEX,
}


class TrackedAssetInputError(ValueError):
    """Caller sent a symbol or asset type this API will not store."""


def normalize_tracked_symbol(symbol: str) -> str:
    text = " ".join(str(symbol or "").split()).upper()
    if not text or not _SYMBOL_RE.fullmatch(text):
        raise TrackedAssetInputError("Symbol is required and must be a ticker")
    return text


def parse_tracked_asset_type(raw: str) -> AssetType:
    """Accept the stored enum names and a spaced mutual-fund label.

    Unknown values are rejected. They used to be stored as stocks, so a
    crypto ticker was later priced from the equity feed.
    """
    folded = " ".join(str(raw or "").split()).upper().replace(" ", "_").replace("-", "_")
    if folded in _ASSET_TYPES:
        return _ASSET_TYPES[folded]
    compact = folded.replace("_", "")
    if compact in _ASSET_TYPES:
        return _ASSET_TYPES[compact]
    raise TrackedAssetInputError(
        "Unknown asset type. Use STOCK, CRYPTO, ETF, MUTUAL_FUND, or INDEX"
    )


def tracked_input_or_422(symbol: str, asset_type: str) -> tuple[str, AssetType]:
    try:
        return normalize_tracked_symbol(symbol), parse_tracked_asset_type(asset_type)
    except TrackedAssetInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class TrackedAssetCreate(BaseModel):
    """Schema for tracking an asset."""
    symbol: str
    name: str
    asset_type: str  # STOCK, CRYPTO, ETF, MUTUAL_FUND, INDEX
    exchange: Optional[str] = None


class TrackedAssetResponse(BaseModel):
    """Schema for tracked asset response."""
    id: str
    symbol: str
    name: str
    asset_type: str
    exchange: Optional[str]
    tracked_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[TrackedAssetResponse])
async def get_tracked_assets(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all tracked assets for current user."""
    result = await db.execute(
        select(TrackedAsset)
        .filter(TrackedAsset.user_id == current_user.id)
        .order_by(TrackedAsset.tracked_at.desc())
    )
    tracked = result.scalars().all()
    
    return [
        TrackedAssetResponse(
            id=str(t.id),
            symbol=t.symbol,
            name=t.name,
            asset_type=t.asset_type.value if hasattr(t.asset_type, 'value') else str(t.asset_type),
            exchange=t.exchange,
            tracked_at=t.tracked_at
        )
        for t in tracked
    ]


@router.post("/", response_model=TrackedAssetResponse, status_code=201)
async def track_asset(
    asset_data: TrackedAssetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Track a new asset."""
    symbol, asset_type = tracked_input_or_422(asset_data.symbol, asset_data.asset_type)
    # Check if already tracked
    result = await db.execute(
        select(TrackedAsset).filter(
            TrackedAsset.user_id == current_user.id,
            TrackedAsset.symbol == symbol
        )
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        raise HTTPException(status_code=400, detail="Asset already tracked")
    
    # Create tracked asset
    tracked = TrackedAsset(
        user_id=current_user.id,
        symbol=symbol,
        name=asset_data.name,
        asset_type=asset_type,
        exchange=asset_data.exchange
    )
    
    db.add(tracked)
    await db.commit()
    await db.refresh(tracked)
    
    return TrackedAssetResponse(
        id=str(tracked.id),
        symbol=tracked.symbol,
        name=tracked.name,
        asset_type=tracked.asset_type.value,
        exchange=tracked.exchange,
        tracked_at=tracked.tracked_at
    )


@router.delete("/{symbol}", status_code=204)
async def untrack_asset(
    symbol: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Stop tracking an asset."""
    result = await db.execute(
        select(TrackedAsset).filter(
            TrackedAsset.user_id == current_user.id,
            TrackedAsset.symbol == symbol.upper()
        )
    )
    tracked = result.scalar_one_or_none()
    
    if not tracked:
        raise HTTPException(status_code=404, detail="Tracked asset not found")
    
    await db.delete(tracked)
    await db.commit()


@router.post("/sync", response_model=List[TrackedAssetResponse])
async def sync_tracked_assets(
    assets: List[TrackedAssetCreate],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Sync tracked assets from client - useful for initial migration from localStorage.
    Adds any assets that aren't already tracked.
    """
    added = []
    prepared = [
        (
            *tracked_input_or_422(asset_data.symbol, asset_data.asset_type),
            asset_data,
        )
        for asset_data in assets
    ]

    for symbol, asset_type, asset_data in prepared:
        # Check if already tracked
        result = await db.execute(
            select(TrackedAsset).filter(
                TrackedAsset.user_id == current_user.id,
                TrackedAsset.symbol == symbol
            )
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            continue
        
        # Create tracked asset
        tracked = TrackedAsset(
            user_id=current_user.id,
            symbol=symbol,
            name=asset_data.name,
            asset_type=asset_type,
            exchange=asset_data.exchange
        )
        
        db.add(tracked)
        added.append(tracked)
    
    if added:
        await db.commit()
        for t in added:
            await db.refresh(t)
    
    # Return all tracked assets
    result = await db.execute(
        select(TrackedAsset)
        .filter(TrackedAsset.user_id == current_user.id)
        .order_by(TrackedAsset.tracked_at.desc())
    )
    all_tracked = result.scalars().all()
    
    return [
        TrackedAssetResponse(
            id=str(t.id),
            symbol=t.symbol,
            name=t.name,
            asset_type=t.asset_type.value if hasattr(t.asset_type, 'value') else str(t.asset_type),
            exchange=t.exchange,
            tracked_at=t.tracked_at
        )
        for t in all_tracked
    ]

