from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sqlalchemy import MetaData, create_engine, select

CURRENT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = CURRENT_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models import Base

TABLE_ORDER = [
    "users",
    "auth_sessions",
    "user_preferences",
    "portfolios",
    "portfolio_profiles",
    "holdings",
    "price_snapshots",
    "ai_reports",
    "portfolio_daily_snapshots",
    "holding_daily_snapshots",
    "risk_events",
    "notifications",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Migrate local SQLite data into a MySQL database.")
    parser.add_argument(
        "--sqlite-url",
        default="sqlite:///backend/data/proana.db",
        help="Source SQLite URL. Default: sqlite:///backend/data/proana.db",
    )
    parser.add_argument(
        "--mysql-url",
        required=True,
        help="Target MySQL URL, for example mysql+pymysql://root:root@127.0.0.1:3306/proana?charset=utf8mb4",
    )
    parser.add_argument(
        "--truncate-target",
        action="store_true",
        help="Delete target table data before import.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    sqlite_url = args.sqlite_url
    if sqlite_url.startswith("sqlite:///"):
        maybe_file = Path(sqlite_url.replace("sqlite:///", "", 1))
        if not maybe_file.exists():
            raise SystemExit(f"SQLite file not found: {maybe_file}")

    source_engine = create_engine(sqlite_url, future=True)
    target_engine = create_engine(args.mysql_url, future=True, pool_pre_ping=True)

    Base.metadata.create_all(bind=target_engine)

    source_metadata = MetaData()
    source_metadata.reflect(bind=source_engine)

    with source_engine.connect() as source_conn, target_engine.begin() as target_conn:
        for table_name in TABLE_ORDER:
            source_table = source_metadata.tables.get(table_name)
            target_table = Base.metadata.tables.get(table_name)
            if source_table is None or target_table is None:
                print(f"[skip] {table_name}")
                continue

            rows = [dict(row._mapping) for row in source_conn.execute(select(source_table)).fetchall()]
            if args.truncate_target:
                target_conn.execute(target_table.delete())

            if rows:
                target_conn.execute(target_table.insert(), rows)
            print(f"[ok] {table_name}: {len(rows)} rows")

    source_engine.dispose()
    target_engine.dispose()
    print("Migration completed.")


if __name__ == "__main__":
    main()
