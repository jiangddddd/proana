from __future__ import annotations

from sqlalchemy.orm import Session

from ..services.market_data_service import MarketDataService


def run(db: Session, start_date: str, end_date: str, exchange: str = "SSE") -> int:
    service = MarketDataService.from_settings(db)
    return service.sync_trade_calendar(start_date=start_date, end_date=end_date, exchange=exchange)

