from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import HoldingDailySnapshot, Portfolio, PriceSnapshot, User
from ..schemas import HoldingSnapshotRead, PortfolioRead, PriceSnapshotRead, SnapshotBundleResponse
from ..security import get_current_user
from ..services.analysis import build_snapshot_point

router = APIRouter(prefix="/api/snapshots", tags=["snapshots"])


def get_portfolio_or_404(db: Session, portfolio_id: str, user_id: str) -> Portfolio:
    portfolio = db.scalars(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == user_id)
        .options(
            selectinload(Portfolio.snapshots),
            selectinload(Portfolio.holding_snapshots),
        )
    ).first()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")
    return portfolio


@router.get("/portfolio/{portfolio_id}", response_model=SnapshotBundleResponse)
def get_snapshot_bundle(
    portfolio_id: str,
    trade_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SnapshotBundleResponse:
    portfolio = get_portfolio_or_404(db, portfolio_id, current_user.id)
    target_date = trade_date or max((item.snapshot_date for item in portfolio.snapshots), default=None)
    holding_snapshots = [
        item for item in portfolio.holding_snapshots if target_date is None or item.trade_date == target_date
    ]
    price_snapshots = []
    if holding_snapshots:
        snapshot_keys = {(item.symbol, target_date) for item in holding_snapshots if target_date is not None}
        for symbol, day in snapshot_keys:
            price_snapshots.extend(
                db.scalars(
                    select(PriceSnapshot)
                    .where(PriceSnapshot.symbol == symbol, PriceSnapshot.trade_date == day)
                    .order_by(PriceSnapshot.market.asc())
                ).all()
            )

    return SnapshotBundleResponse(
        portfolio=PortfolioRead.model_validate(portfolio),
        portfolio_snapshots=[build_snapshot_point(item) for item in sorted(portfolio.snapshots, key=lambda row: row.snapshot_date)],
        holding_snapshots=[HoldingSnapshotRead.model_validate(item) for item in holding_snapshots],
        price_snapshots=[PriceSnapshotRead.model_validate(item) for item in price_snapshots],
    )
