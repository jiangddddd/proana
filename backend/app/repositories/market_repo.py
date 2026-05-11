from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from ..models import PriceSnapshot, SecurityPriceDaily, TradeCalendar


def _parse_date(value: str | date | None) -> date | None:
    if value in (None, "", "None"):
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, datetime):
        return value.date()
    text = str(value).strip()
    if not text:
        return None
    for fmt in ("%Y%m%d", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _as_float(value):
    if value in (None, "", "None"):
        return None
    return float(value)


def _as_int(value):
    if value in (None, "", "None"):
        return None
    return int(float(value))


class MarketRepository:
    def __init__(self, db: Session):
        self.db = db

    def bulk_upsert_trade_calendar(self, records: list[dict]) -> int:
        if not records:
            return 0

        affected = 0
        for payload in records:
            exchange = str(payload.get("exchange") or "").strip()
            cal_date = _parse_date(payload.get("cal_date"))
            if not exchange or cal_date is None:
                continue
            item = self.db.scalars(
                select(TradeCalendar).where(
                    TradeCalendar.exchange == exchange,
                    TradeCalendar.cal_date == cal_date,
                )
            ).first()
            if not item:
                item = TradeCalendar(exchange=exchange, cal_date=cal_date, is_open=0)
                self.db.add(item)
            item.market = str(payload.get("market") or "").strip() or item.market
            item.is_open = 1 if str(payload.get("is_open") or "0") in {"1", "Y", "true", "True"} else 0
            item.pretrade_date = _parse_date(payload.get("pretrade_date"))
            item.source = str(payload.get("source") or "tushare")
            affected += 1
        self.db.flush()
        return affected

    def backfill_nexttrade_date(self, market: str, exchange: str) -> int:
        rows = self.db.scalars(
            select(TradeCalendar)
            .where(TradeCalendar.market == market, TradeCalendar.exchange == exchange)
            .order_by(TradeCalendar.cal_date.desc())
        ).all()

        nexttrade_date = None
        updated = 0
        for row in rows:
            row.nexttrade_date = nexttrade_date
            if row.is_open:
                nexttrade_date = row.cal_date
            updated += 1
        self.db.flush()
        return updated

    def bulk_upsert_daily_prices(self, records: list[dict]) -> int:
        if not records:
            return 0

        affected = 0
        for payload in records:
            ts_code = str(payload.get("ts_code") or "").strip()
            trade_date = _parse_date(payload.get("trade_date"))
            if not ts_code or trade_date is None:
                continue
            item = self.db.scalars(
                select(SecurityPriceDaily).where(
                    SecurityPriceDaily.ts_code == ts_code,
                    SecurityPriceDaily.trade_date == trade_date,
                )
            ).first()
            if not item:
                item = SecurityPriceDaily(ts_code=ts_code, trade_date=trade_date)
                self.db.add(item)

            item.security_id = payload.get("security_id") or item.security_id
            item.open_price = _as_float(payload.get("open"))
            item.high_price = _as_float(payload.get("high"))
            item.low_price = _as_float(payload.get("low"))
            item.close_price = _as_float(payload.get("close"))
            item.pre_close_price = _as_float(payload.get("pre_close"))
            item.change_amount = _as_float(payload.get("change"))
            item.pct_chg = _as_float(payload.get("pct_chg"))
            item.vol = _as_int(payload.get("vol"))
            item.amount = _as_float(payload.get("amount"))
            item.source = str(payload.get("source") or "tushare")
            affected += 1
        self.db.flush()
        return affected

    def bulk_upsert_adj_factors(self, records: list[dict]) -> int:
        if not records:
            return 0

        affected = 0
        for payload in records:
            ts_code = str(payload.get("ts_code") or "").strip()
            trade_date = _parse_date(payload.get("trade_date"))
            if not ts_code or trade_date is None:
                continue
            item = self.db.scalars(
                select(SecurityPriceDaily).where(
                    SecurityPriceDaily.ts_code == ts_code,
                    SecurityPriceDaily.trade_date == trade_date,
                )
            ).first()
            if not item:
                item = SecurityPriceDaily(
                    ts_code=ts_code,
                    trade_date=trade_date,
                    security_id=payload.get("security_id"),
                )
                self.db.add(item)
            item.adj_factor = _as_float(payload.get("adj_factor"))
            item.source = str(payload.get("source") or "tushare")
            affected += 1
        self.db.flush()
        return affected

    def bulk_upsert_price_snapshots(self, records: list[dict]) -> int:
        if not records:
            return 0

        affected = 0
        for payload in records:
            symbol = str(payload.get("symbol") or "").strip()
            market = str(payload.get("market") or "").strip()
            trade_date = _parse_date(payload.get("trade_date"))
            if not symbol or not market or trade_date is None:
                continue
            item = self.db.scalars(
                select(PriceSnapshot).where(
                    PriceSnapshot.symbol == symbol,
                    PriceSnapshot.market == market,
                    PriceSnapshot.trade_date == trade_date,
                )
            ).first()
            if not item:
                item = PriceSnapshot(symbol=symbol, market=market, trade_date=trade_date, close_price=0)
                self.db.add(item)
            item.open_price = _as_float(payload.get("open_price"))
            item.close_price = _as_float(payload.get("close_price"))
            item.high_price = _as_float(payload.get("high_price"))
            item.low_price = _as_float(payload.get("low_price"))
            item.prev_close = _as_float(payload.get("prev_close"))
            item.change_percent = _as_float(payload.get("change_percent"))
            item.volume = _as_int(payload.get("volume"))
            item.quote_source = str(payload.get("quote_source") or "tushare")
            affected += 1
        self.db.flush()
        return affected

    def get_daily_prices_by_ts_codes(self, ts_codes: list[str], trade_date: date) -> dict[str, SecurityPriceDaily]:
        if not ts_codes:
            return {}
        rows = self.db.scalars(
            select(SecurityPriceDaily).where(
                and_(SecurityPriceDaily.ts_code.in_(ts_codes), SecurityPriceDaily.trade_date == trade_date)
            )
        ).all()
        return {item.ts_code: item for item in rows}
