"""初始化 benchmark_info 表数据。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.config import BENCHMARK_SYMBOL_MAP, settings
from app.models import BenchmarkInfo

def main():
    engine = create_engine(settings.resolved_database_url)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    count = 0
    for name, meta in BENCHMARK_SYMBOL_MAP.items():
        existing = db.scalar(select(BenchmarkInfo).where(BenchmarkInfo.symbol == meta["tushare"]))
        if existing:
            existing.name = meta["name"]
            existing.market = meta["market"]
            existing.yahoo_symbol = meta.get("yahoo")
            existing.tushare_symbol = meta.get("tushare")
            existing.is_active = True
        else:
            bm = BenchmarkInfo(
                name=meta["name"],
                symbol=meta["tushare"],
                market=meta["market"],
                yahoo_symbol=meta.get("yahoo"),
                tushare_symbol=meta.get("tushare"),
                category="宽基指数",
                description=f"{meta['market']} 基准指数",
                is_active=True,
            )
            db.add(bm)
        count += 1
        print(f"  {'UPDATE' if existing else 'INSERT'} {meta['name']} ({meta['tushare']})")

    db.commit()
    db.close()
    print(f"\nDone. {count} benchmarks initialized.")

if __name__ == "__main__":
    main()
