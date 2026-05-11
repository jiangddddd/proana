import sys
import time

sys.stdout.reconfigure(line_buffering=True)

from app.database import SessionLocal
from app.core.config import settings
from app.integrations.tushare_client import TushareClient
from app.services.market_data_service import MarketDataService


def _fetch_us_indices_with_retry(ts_client, max_retries=3):
    for attempt in range(1, max_retries + 1):
        df = ts_client.ths_index(exchange='US', type='I')
        if hasattr(df, 'shape') and df.shape[0] > 0:
            return df
        print(f"ths_index US 返回空，重试 {attempt}/{max_retries}...", flush=True)
        time.sleep(2)
    return df


db = SessionLocal()
ts_client = TushareClient(settings.tushare_token, http_url=settings.tushare_http_url)
service = MarketDataService(db, ts_client)

print("开始同步美股行业映射...", flush=True)
# 先确保 US ths_index 有数据
_fetch_us_indices_with_retry(ts_client)
result_us = service.sync_us_stock_industry_map()
print(f"美股行业映射同步完成: {result_us}", flush=True)

print("开始同步港股行业映射...", flush=True)
result_hk = service.sync_hk_stock_industry_map()
print(f"港股行业映射同步完成: {result_hk}", flush=True)

db.close()
print("全部完成", flush=True)
