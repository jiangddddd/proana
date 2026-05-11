#!/usr/bin/env python3
"""盘后定时任务入口：同步日线 → 更新持仓收盘价 → 生成快照。"""
from __future__ import annotations

import sys
from pathlib import Path

# 将 backend 加入路径
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal
from app.services.market_data_service import MarketDataService


def main() -> int:
    print("Starting post-market sync...", flush=True)
    db = SessionLocal()
    try:
        service = MarketDataService.from_settings(db)
        print("Service initialized", flush=True)
        result = service.run_post_market_sync()
        print(result, flush=True)
        return 0 if result.get("status") == "success" else 1
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
