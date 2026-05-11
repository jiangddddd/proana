import json
import sys

sys.stdout.reconfigure(line_buffering=True)

from app.database import SessionLocal
from app.core.config import settings
from app.integrations.tushare_client import TushareClient
from app.services.market_data_service import MarketDataService


db = SessionLocal()
service = MarketDataService(db, TushareClient(settings.tushare_token, http_url=settings.tushare_http_url))

# 美股：从本地缓存 JSON 读取行业指数，避免 ths_index 接口不稳定
print("开始同步美股行业映射...", flush=True)
with open("data/us_ths_indices.json", "r", encoding="utf-8") as f:
    us_index_records = json.load(f)

result_us = service._sync_market_industry_map("美股", "US", index_records=us_index_records)
print(f"美股行业映射同步完成: {result_us}", flush=True)

# 港股：直接调用接口
print("开始同步港股行业映射...", flush=True)
result_hk = service.sync_hk_stock_industry_map()
print(f"港股行业映射同步完成: {result_hk}", flush=True)

db.close()
print("全部完成", flush=True)
