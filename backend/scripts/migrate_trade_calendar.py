from app.core.database import engine
from sqlalchemy import text

with engine.begin() as conn:
    result = conn.execute(text("SHOW COLUMNS FROM trade_calendar LIKE 'market'"))
    if not result.fetchone():
        conn.execute(text("ALTER TABLE trade_calendar ADD COLUMN market VARCHAR(16) NOT NULL DEFAULT '' AFTER id"))
        conn.execute(text("ALTER TABLE trade_calendar ADD INDEX idx_market_date (market, cal_date)"))
        conn.execute(text("ALTER TABLE trade_calendar ADD INDEX idx_market_isopen_date (market, is_open, cal_date)"))
        print("Added market column and indexes")
    else:
        print("market column already exists")

    result2 = conn.execute(text("SHOW COLUMNS FROM trade_calendar LIKE 'nexttrade_date'"))
    if not result2.fetchone():
        conn.execute(text("ALTER TABLE trade_calendar ADD COLUMN nexttrade_date DATE DEFAULT NULL AFTER pretrade_date"))
        print("Added nexttrade_date column")
    else:
        print("nexttrade_date column already exists")
