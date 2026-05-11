"""手动触发基准指数行情同步。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.services.market_data_service import MarketDataService

def main():
    engine = create_engine(settings.resolved_database_url)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    svc = MarketDataService.from_settings(db)
    result = svc.sync_benchmark_quotes(days=30)
    print(result)
    db.close()

if __name__ == "__main__":
    main()
