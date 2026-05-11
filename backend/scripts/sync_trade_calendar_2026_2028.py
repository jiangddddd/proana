import sys

sys.stdout.reconfigure(line_buffering=True)

from app.database import SessionLocal
from app.core.config import settings
from app.integrations.tushare_client import TushareClient
from app.services.market_data_service import MarketDataService


db = SessionLocal()
service = MarketDataService(db, TushareClient(settings.tushare_token, http_url=settings.tushare_http_url))

years = [2026, 2027, 2028]
print(f"开始同步交易日历: {years}", flush=True)

result = service.sync_all_trade_calendars_by_year(years)

for year, counts in result.items():
    print(f"{year}年: {counts}", flush=True)

print("交易日历同步完成", flush=True)
