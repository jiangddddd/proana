from app.core.config import settings
from app.integrations.tushare_client import TushareClient

client = TushareClient(settings.tushare_token, http_url=settings.tushare_http_url)

for api in ['daily', 'hk_daily', 'us_daily', 'fund_daily']:
    try:
        pro = client.pro
        if api == 'daily':
            df = pro.daily(trade_date='20250414', limit=1)
        elif api == 'hk_daily':
            df = pro.hk_daily(trade_date='20250414', limit=1)
        elif api == 'us_daily':
            df = pro.us_daily(trade_date='20250414', limit=1)
        elif api == 'fund_daily':
            df = pro.fund_daily(trade_date='20250414', limit=1)
        shape = df.shape if hasattr(df, 'shape') else 'N/A'
        print(f'{api}: OK, shape={shape}')
    except Exception as e:
        err = str(e)[:80]
        print(f'{api}: ERROR - {err}')
