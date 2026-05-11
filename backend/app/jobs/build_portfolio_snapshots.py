from __future__ import annotations

from sqlalchemy.orm import Session

from ..services.portfolio_snapshot_service import PortfolioSnapshotService


def run(db: Session, trade_date: str) -> dict:
    service = PortfolioSnapshotService(db)
    return service.build_all_daily_snapshots(trade_date=trade_date)
