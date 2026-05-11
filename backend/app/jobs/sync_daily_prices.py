from __future__ import annotations

from sqlalchemy.orm import Session

from ..services.market_data_service import MarketDataService


def run_daily(db: Session, trade_date: str) -> int:
    service = MarketDataService.from_settings(db)
    return service.sync_daily_prices_by_trade_date(trade_date=trade_date)


def run_adj_factor(db: Session, trade_date: str) -> int:
    service = MarketDataService.from_settings(db)
    return service.sync_adj_factor_by_trade_date(trade_date=trade_date)

