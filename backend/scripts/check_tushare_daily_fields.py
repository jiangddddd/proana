from app.core.config import settings
from app.integrations.tushare_client import TushareClient

client = TushareClient(settings.tushare_token, http_url=settings.tushare_http_url)

print("=== A股 daily ===")
df = client.pro.daily(trade_date='20250414', limit=1)
print(df.columns.tolist())

print("\n=== 美股 us_daily ===")
df = client.pro.us_daily(trade_date='20250414', limit=1)
print(df.columns.tolist())

print("\n=== 基金 fund_daily ===")
df = client.pro.fund_daily(trade_date='20250414', limit=1)
print(df.columns.tolist())
