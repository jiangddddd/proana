from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import BENCHMARK_SYMBOL_MAP, settings
from ..integrations.tushare_client import TushareClient
from ..models import (
    BenchmarkInfo,
    BenchmarkQuote,
    Holding,
    HoldingDailySnapshot,
    Portfolio,
    PortfolioDailySnapshot,
    PriceSnapshot,
    SecurityPriceDaily,
    TradeCalendar,
)
from ..repositories.market_repo import MarketRepository
from ..repositories.security_repo import SecurityRepository


def _normalize_date_text(value: str | date | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value.strftime("%Y%m%d")
    text = str(value).strip()
    if not text:
        return None
    if "-" in text:
        return text.replace("-", "")
    return text


def _parse_date(value: str | date | None) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    if "-" in text and len(text) == 10:
        return date(int(text[:4]), int(text[5:7]), int(text[8:10]))
    if len(text) == 8:
        return date(int(text[:4]), int(text[4:6]), int(text[6:8]))
    return None


def _dataframe_to_records(frame: Any) -> list[dict]:
    if frame is None:
        return []
    if hasattr(frame, "where") and hasattr(frame, "notna") and hasattr(frame, "to_dict"):
        # Cast to object first so pandas can preserve Python None values
        # instead of silently keeping NaN/NaT in numeric/object columns.
        return frame.astype(object).where(frame.notna(), None).to_dict(orient="records")
    if isinstance(frame, list):
        return frame
    return []


class MarketDataService:
    def __init__(self, db: Session, ts_client: TushareClient | None):
        self.db = db
        self.ts_client = ts_client
        self.security_repo = SecurityRepository(db)
        self.market_repo = MarketRepository(db)

    @classmethod
    def from_settings(cls, db: Session) -> "MarketDataService":
        if not settings.tushare_enabled:
            raise ValueError("TUSHARE_ENABLED=false，当前未启用 Tushare 数据同步。")
        return cls(db, TushareClient(settings.tushare_token, http_url=settings.tushare_http_url))

    @classmethod
    def for_backfill(cls, db: Session) -> "MarketDataService":
        """用于回填行情，不强制要求 Tushare（港股/美股/基金可走 akshare/yfinance）。"""
        ts_client = None
        if settings.tushare_enabled:
            ts_client = TushareClient(settings.tushare_token, http_url=settings.tushare_http_url)
        return cls(db, ts_client)

    def sync_security_master(self, list_status: str = "L", exchange: str = "", limit: int | None = None) -> int:
        frame = self.ts_client.stock_basic(exchange=exchange, list_status=list_status, limit=limit)
        records = _dataframe_to_records(frame)
        count = self.security_repo.bulk_upsert_securities(records)
        self.db.commit()
        return count

    def sync_a_share_security_master(self, list_status: str = "L", exchange: str = "", limit: int | None = None) -> int:
        frame = self.ts_client.stock_basic(exchange=exchange, list_status=list_status, limit=limit)
        records = _dataframe_to_records(frame)
        count = self.security_repo.bulk_upsert_a_share_securities(records)
        self.db.commit()
        return count

    def sync_hk_stock_security_master(self, list_status: str = "L", limit: int | None = None) -> int:
        frame = self.ts_client.hk_basic(list_status=list_status, limit=limit)
        records = _dataframe_to_records(frame)
        count = self.security_repo.bulk_upsert_hk_stock_securities(records)
        self.db.commit()
        return count

    def sync_us_stock_security_master(self, list_status: str = "L", limit: int | None = None) -> int:
        batch_size = 5000
        all_frames = []
        offset = 0
        while True:
            frame = self.ts_client.us_basic(list_status=list_status, limit=batch_size, offset=offset)
            if frame is None or (hasattr(frame, "empty") and frame.empty):
                break
            all_frames.append(frame)
            batch_len = len(frame)
            if limit is not None and offset + batch_len >= limit:
                break
            if batch_len < batch_size:
                break
            offset += batch_size

        if not all_frames:
            return 0

        import pandas as pd

        combined = pd.concat(all_frames, ignore_index=True)
        combined = combined.dropna(subset=["ts_code"])
        combined = combined.drop_duplicates(subset=["ts_code"])
        records = _dataframe_to_records(combined)
        count = self.security_repo.bulk_upsert_us_stock_securities(records)
        self.db.commit()
        return count

    def sync_cn_public_fund_master(self, market: str = "E", status: str = "L", limit: int | None = None) -> int:
        frame = self.ts_client.fund_basic(market=market, status=status, limit=limit)
        records = _dataframe_to_records(frame)
        count = self.security_repo.bulk_upsert_cn_public_funds(records)
        self.db.commit()
        return count

    @staticmethod
    def _normalize_industry_member_code(market: str, value: str | None) -> str:
        text = str(value or "").strip()
        if not text:
            return ""
        base = text.split(".")[0].upper()
        if market == "港股":
            return base.zfill(5)
        return base

    def _sync_market_industry_map(
        self,
        market: str,
        exchange: str,
        index_limit: int | None = None,
        index_records: list[dict] | None = None,
    ) -> dict[str, int]:
        if index_records is None:
            index_frame = self.ts_client.ths_index(exchange=exchange, type="I", limit=index_limit)
            index_records = _dataframe_to_records(index_frame)

        # 对每个 code 只保留一个行业：优先保留成员数量更少的子行业（更精准）
        code_to_industry: dict[str, dict] = {}
        industry_count = 0
        for index_payload in index_records:
            industry_code = str(index_payload.get("ts_code") or "").strip()
            industry_name = str(index_payload.get("name") or "").strip()
            member_count = int(index_payload.get("count") or 999999)
            if not industry_code or not industry_name:
                continue
            industry_count += 1
            member_frame = self.ts_client.ths_member(ts_code=industry_code)
            member_records = _dataframe_to_records(member_frame)
            for member in member_records:
                code = self._normalize_industry_member_code(market, member.get("con_code"))
                if not code:
                    continue
                existing = code_to_industry.get(code)
                if not existing or member_count < existing["member_count"]:
                    code_to_industry[code] = {
                        "code": code,
                        "industry_code": industry_code,
                        "industry_name": industry_name,
                        "member_count": member_count,
                    }

        mapping_records = [
            {"code": item["code"], "industry_code": item["industry_code"], "industry_name": item["industry_name"]}
            for item in code_to_industry.values()
        ]
        mapping_count = self.security_repo.replace_security_industry_map(market, "ths", mapping_records)
        self.db.commit()
        return {"industry_count": industry_count, "mapping_count": mapping_count}

    def sync_hk_stock_industry_map(self, index_limit: int | None = None) -> dict[str, int]:
        return self._sync_market_industry_map("港股", "HK", index_limit=index_limit)

    def sync_us_stock_industry_map(self, index_limit: int | None = None) -> dict[str, int]:
        return self._sync_market_industry_map("美股", "US", index_limit=index_limit)

    def sync_all_market_masters(
        self,
        stock_list_status: str = "L",
        stock_exchange: str = "",
        fund_market: str = "E",
        fund_status: str = "L",
        limit: int | None = None,
    ) -> dict[str, int]:
        return {
            "a_share": self.sync_a_share_security_master(list_status=stock_list_status, exchange=stock_exchange, limit=limit),
            "hk_stock": self.sync_hk_stock_security_master(list_status=stock_list_status, limit=limit),
            "us_stock": self.sync_us_stock_security_master(list_status=stock_list_status, limit=limit),
            "cn_public_fund": self.sync_cn_public_fund_master(market=fund_market, status=fund_status, limit=limit),
        }

    def sync_hk_us_industry_maps(self, index_limit: int | None = None) -> dict[str, dict[str, int]]:
        return {
            "hk_stock": self.sync_hk_stock_industry_map(index_limit=index_limit),
            "us_stock": self.sync_us_stock_industry_map(index_limit=index_limit),
        }

    def _normalize_trade_cal_records(
        self,
        frame: Any,
        market: str,
        exchange: str,
        source: str,
    ) -> list[dict]:
        records = _dataframe_to_records(frame)
        normalized: list[dict] = []
        for payload in records:
            cal_date = _normalize_date_text(payload.get("cal_date"))
            pretrade_date = _normalize_date_text(payload.get("pretrade_date"))
            if not cal_date:
                continue
            is_open = str(payload.get("is_open") or "0").strip()
            normalized.append(
                {
                    "market": market,
                    "exchange": exchange,
                    "cal_date": cal_date,
                    "is_open": is_open,
                    "pretrade_date": pretrade_date,
                    "source": source,
                }
            )
        return normalized

    def sync_trade_calendar(self, start_date: str, end_date: str, exchange: str = "SSE") -> int:
        frame = self.ts_client.trade_cal(
            exchange=exchange,
            start_date=_normalize_date_text(start_date),
            end_date=_normalize_date_text(end_date),
        )
        records = self._normalize_trade_cal_records(frame, market="CN_A", exchange=exchange, source="tushare.trade_cal")
        count = self.market_repo.bulk_upsert_trade_calendar(records)
        self.db.commit()
        return count

    def sync_hk_trade_calendar(self, start_date: str, end_date: str) -> int:
        frame = self.ts_client.hk_tradecal(
            start_date=_normalize_date_text(start_date),
            end_date=_normalize_date_text(end_date),
        )
        records = self._normalize_trade_cal_records(frame, market="HK", exchange="HK", source="tushare.hk_tradecal")
        count = self.market_repo.bulk_upsert_trade_calendar(records)
        self.db.commit()
        return count

    def sync_us_trade_calendar(self, start_date: str, end_date: str) -> int:
        frame = self.ts_client.us_tradecal(
            start_date=_normalize_date_text(start_date),
            end_date=_normalize_date_text(end_date),
        )
        records = self._normalize_trade_cal_records(frame, market="US", exchange="US", source="tushare.us_tradecal")
        count = self.market_repo.bulk_upsert_trade_calendar(records)
        self.db.commit()
        return count

    def sync_all_trade_calendars_by_year(self, years: list[int]) -> dict[str, dict[str, int]]:
        result: dict[str, dict[str, int]] = {}
        for year in years:
            start_date = f"{year}0101"
            end_date = f"{year}1231"
            result[str(year)] = {
                "CN_A_SSE": self.sync_trade_calendar(start_date, end_date, exchange="SSE"),
                "CN_A_SZSE": self.sync_trade_calendar(start_date, end_date, exchange="SZSE"),
                "HK": self.sync_hk_trade_calendar(start_date, end_date),
                "US": self.sync_us_trade_calendar(start_date, end_date),
            }
            self.market_repo.backfill_nexttrade_date("CN_A", "SSE")
            self.market_repo.backfill_nexttrade_date("CN_A", "SZSE")
            self.market_repo.backfill_nexttrade_date("HK", "HK")
            self.market_repo.backfill_nexttrade_date("US", "US")
            self.db.commit()
        return result

    def _normalize_daily_records(
        self,
        records: list[dict],
        source_label: str,
        default_market: str,
    ) -> tuple[list[dict], list[dict]]:
        """返回 (history_records, current_records)"""
        history_records: list[dict] = []
        current_records: list[dict] = []

        ts_codes = [str(item.get("ts_code")) for item in records if item.get("ts_code")]
        security_map = self.security_repo.get_security_id_map(ts_codes)

        for item in records:
            ts_code = str(item.get("ts_code") or "").strip()
            if not ts_code:
                continue
            trade_date = _normalize_date_text(item.get("trade_date"))
            if not trade_date:
                continue

            # 统一字段名
            open_val = item.get("open")
            high_val = item.get("high")
            low_val = item.get("low")
            close_val = item.get("close")
            if close_val is None:
                continue
            pre_close_val = item.get("pre_close")
            change_val = item.get("change")
            pct_chg_val = item.get("pct_chg") if item.get("pct_chg") is not None else item.get("pct_change")
            vol_val = item.get("vol")
            amount_val = item.get("amount")

            history_records.append(
                {
                    "security_id": security_map.get(ts_code),
                    "ts_code": ts_code,
                    "trade_date": trade_date,
                    "open": open_val,
                    "high": high_val,
                    "low": low_val,
                    "close": close_val,
                    "pre_close": pre_close_val,
                    "change": change_val,
                    "pct_chg": pct_chg_val,
                    "vol": vol_val,
                    "amount": amount_val,
                    "source": source_label,
                }
            )

            symbol = ts_code.split(".")[0] if "." in ts_code else ts_code
            market = default_market
            if default_market == "A股":
                suffix = ts_code.split(".")[-1].upper() if "." in ts_code else ""
                market = "A股" if suffix in ("SH", "SZ", "SS", "BJ") else "A股"
            elif default_market == "基金":
                market = "基金"
            elif default_market == "港股":
                market = "港股"
            elif default_market == "美股":
                market = "美股"

            current_records.append(
                {
                    "symbol": symbol,
                    "market": market,
                    "trade_date": _parse_date(trade_date),
                    "open_price": open_val,
                    "close_price": close_val,
                    "high_price": high_val,
                    "low_price": low_val,
                    "prev_close": pre_close_val,
                    "change_percent": pct_chg_val,
                    "volume": vol_val,
                    "quote_source": source_label,
                }
            )

        return history_records, current_records

    def _sync_daily_prices_for_source(
        self,
        api_func,
        trade_date: str,
        source_label: str,
        default_market: str,
    ) -> dict[str, int]:
        frame = api_func(trade_date=_normalize_date_text(trade_date))
        records = _dataframe_to_records(frame)
        if not records:
            return {"history": 0, "current": 0}
        history_records, current_records = self._normalize_daily_records(records, source_label, default_market)

        # 去重：同一批次内相同键只保留第一条
        seen_history: set[tuple[str, str]] = set()
        deduped_history: list[dict] = []
        for rec in history_records:
            key = (rec.get("ts_code") or "", rec.get("trade_date") or "")
            if key in seen_history:
                continue
            seen_history.add(key)
            deduped_history.append(rec)

        seen_current: set[tuple[str, str, date | None]] = set()
        deduped_current: list[dict] = []
        for rec in current_records:
            key = (rec.get("symbol") or "", rec.get("market") or "", rec.get("trade_date"))
            if key in seen_current:
                continue
            seen_current.add(key)
            deduped_current.append(rec)

        history_count = self.market_repo.bulk_upsert_daily_prices(deduped_history)
        current_count = self.market_repo.bulk_upsert_price_snapshots(deduped_current)
        self.db.commit()
        return {"history": history_count, "current": current_count}

    def sync_daily_prices_by_trade_date(self, trade_date: str) -> int:
        # A股
        result = self._sync_daily_prices_for_source(self.ts_client.daily, trade_date, "tushare.daily", "A股")
        return result["history"] + result["current"]

    def sync_all_daily_prices_by_trade_date(self, trade_date: str) -> dict[str, dict[str, int]]:
        results: dict[str, dict[str, int]] = {}
        # A股
        results["a_share"] = self._sync_daily_prices_for_source(self.ts_client.daily, trade_date, "tushare.daily", "A股")
        # 美股
        results["us_stock"] = self._sync_daily_prices_for_source(self.ts_client.us_daily, trade_date, "tushare.us_daily", "美股")
        # 基金
        results["cn_public_fund"] = self._sync_daily_prices_for_source(self.ts_client.fund_daily, trade_date, "tushare.fund_daily", "基金")
        # 港股（权限不足时可能报错，做兼容）
        try:
            results["hk_stock"] = self._sync_daily_prices_for_source(self.ts_client.hk_daily, trade_date, "tushare.hk_daily", "港股")
        except Exception as exc:
            results["hk_stock"] = {"history": 0, "current": 0, "error": str(exc)}
        return results

    def sync_adj_factor_by_trade_date(self, trade_date: str) -> int:
        frame = self.ts_client.adj_factor(trade_date=_normalize_date_text(trade_date))
        records = _dataframe_to_records(frame)
        security_map = self.security_repo.get_security_id_map([str(item.get("ts_code")) for item in records if item.get("ts_code")])
        for item in records:
            item["security_id"] = security_map.get(str(item.get("ts_code") or ""))
        count = self.market_repo.bulk_upsert_adj_factors(records)
        self.db.commit()
        return count




    # ------------------------------------------------------------------
    # Scheduled post-market sync ( Holdings-first )
    # ------------------------------------------------------------------

    def _get_ts_code_for_holding(self, holding: Holding) -> str | None:
        from sqlalchemy import select
        from ..models import ASharePublicFund, AShareSecurity, HKStockSecurity, USStockSecurity

        if holding.market == "A股":
            row = self.db.scalar(select(AShareSecurity).where(AShareSecurity.symbol == holding.symbol))
            return row.ts_code if row else None
        if holding.market == "港股":
            row = self.db.scalar(select(HKStockSecurity).where(HKStockSecurity.symbol == holding.symbol))
            return row.ts_code if row else None
        if holding.market == "美股":
            row = self.db.scalar(select(USStockSecurity).where(USStockSecurity.symbol == holding.symbol))
            return row.ts_code if row else None
        if holding.market == "基金":
            row = self.db.scalar(select(ASharePublicFund).where(ASharePublicFund.symbol == holding.symbol))
            return row.ts_code if row else None
        return None

    def _get_daily_api_for_market(self, market: str):
        api_map = {
            "A股": self.ts_client.daily,
            "港股": self.ts_client.hk_daily,
            "美股": self.ts_client.us_daily,
            "基金": self.ts_client.fund_daily,
        }
        return api_map.get(market)

    def _get_ts_code_for_symbol(self, symbol: str, market: str) -> str | None:
        from sqlalchemy import select
        from ..models import ASharePublicFund, AShareSecurity, HKStockSecurity, USStockSecurity

        if market == "A股":
            row = self.db.scalar(select(AShareSecurity).where(AShareSecurity.symbol == symbol))
            return row.ts_code if row else None
        if market == "港股":
            row = self.db.scalar(select(HKStockSecurity).where(HKStockSecurity.symbol == symbol))
            return row.ts_code if row else None
        if market == "美股":
            row = self.db.scalar(select(USStockSecurity).where(USStockSecurity.symbol == symbol))
            return row.ts_code if row else None
        if market == "基金":
            row = self.db.scalar(select(ASharePublicFund).where(ASharePublicFund.symbol == symbol))
            return row.ts_code if row else None
        return None

    def backfill_holding_price(self, holding: Holding) -> bool:
        """
        为单个 holding 回填最近一个已完成交易日的收盘价。
        不预先计算交易日，直接调接口，用接口返回的日期作为 trade_date。
        美股/港股：yfinance -> akshare -> tushare
        A股：akshare -> tushare
        基金：akshare 基金净值接口 -> tushare fund_daily
        更新 holding 的 manual_latest_price / manual_prev_close / trade_date。
        返回是否成功更新价格。
        """
        from .market_data import fetch_akshare_daily_quote, fetch_crypto_quote, fetch_yfinance_daily_quote
        from datetime import timedelta, date

        ts_code = self._get_ts_code_for_symbol(holding.symbol, holding.market)

        def _is_quote_unchanged(quote: dict[str, Any]) -> bool:
            """接口返回的数据与持仓当前值完全一致 → 无需重复写入。"""
            if not quote or quote.get("close") is None:
                return False
            quote_date = _parse_date(_normalize_date_text(quote.get("trade_date"))) if quote.get("trade_date") else None
            if quote_date and holding.trade_date and quote_date == holding.trade_date:
                if quote["close"] == holding.manual_latest_price:
                    return True
            return False

        def _apply_quote(quote: dict[str, Any]) -> bool:
            if not quote or quote.get("close") is None:
                return False
            if _is_quote_unchanged(quote):
                return True
            trade_date = _parse_date(_normalize_date_text(quote.get("trade_date"))) if quote.get("trade_date") else date.today()
            # 写入 price_snapshots（无论 ts_code 是否存在）
            current_rec = {
                "symbol": holding.symbol,
                "market": holding.market,
                "trade_date": trade_date,
                "open_price": quote.get("open"),
                "close_price": quote.get("close"),
                "high_price": quote.get("high"),
                "low_price": quote.get("low"),
                "prev_close": quote.get("prev_close"),
                "change_percent": quote.get("change_percent"),
                "volume": quote.get("volume"),
                "quote_source": quote.get("source", "unknown"),
            }
            self.market_repo.bulk_upsert_price_snapshots([current_rec])
            if ts_code:
                trade_date_norm = _normalize_date_text(trade_date)
                history_rec = {
                    "security_id": self.security_repo.get_security_id_map([ts_code]).get(ts_code),
                    "ts_code": ts_code,
                    "trade_date": trade_date_norm,
                    "open": quote.get("open"),
                    "high": quote.get("high"),
                    "low": quote.get("low"),
                    "close": quote.get("close"),
                    "pre_close": quote.get("prev_close"),
                    "change": None,
                    "pct_chg": None,
                    "vol": quote.get("volume"),
                    "amount": None,
                    "source": quote.get("source", "unknown"),
                }
                self.market_repo.bulk_upsert_daily_prices([history_rec])
            self.db.commit()
            holding.manual_latest_price = quote["close"]
            if quote.get("prev_close") is not None:
                holding.manual_prev_close = quote["prev_close"]
            holding.trade_date = trade_date
            return True

        # 美股 / 港股：yfinance -> akshare -> tushare
        if holding.market in {"港股", "美股"}:
            quote = fetch_yfinance_daily_quote(holding.symbol, holding.market)
            if _apply_quote(quote):
                return True
            quote = fetch_akshare_daily_quote(holding.symbol, holding.market)
            if _apply_quote(quote):
                return True
            # Tushare fallback：不传 trade_date，取返回的最后一条（最近交易日）
            if ts_code:
                try:
                    end = date.today().strftime("%Y%m%d")
                    start = (date.today() - timedelta(days=5)).strftime("%Y%m%d")
                    frame = self._get_daily_api_for_market(holding.market)(ts_code=ts_code, start_date=start, end_date=end)
                    records = _dataframe_to_records(frame)
                except Exception:
                    records = []
                if records:
                    last_rec = records[0]  # tushare 返回降序，第一条是最新
                    quote = {
                        "close": last_rec.get("close"),
                        "prev_close": last_rec.get("pre_close"),
                        "open": last_rec.get("open"),
                        "high": last_rec.get("high"),
                        "low": last_rec.get("low"),
                        "volume": last_rec.get("vol"),
                        "trade_date": last_rec.get("trade_date"),
                        "source": "tushare",
                    }
                    if _apply_quote(quote):
                        return True
            return False

        # 基金：akshare 基金净值接口 -> tushare fallback
        if holding.market == "基金":
            quote = fetch_akshare_daily_quote(holding.symbol, holding.market)
            if _apply_quote(quote):
                return True
            # Tushare 基金日报 fallback
            if ts_code and self.ts_client:
                try:
                    end = date.today().strftime("%Y%m%d")
                    start = (date.today() - timedelta(days=5)).strftime("%Y%m%d")
                    frame = self.ts_client.fund_daily(ts_code=ts_code, start_date=start, end_date=end)
                    records = _dataframe_to_records(frame)
                except Exception:
                    records = []
                if records:
                    last_rec = records[0]  # tushare 返回降序，第一条是最新
                    quote = {
                        "close": last_rec.get("close"),
                        "prev_close": last_rec.get("pre_close"),
                        "open": None,
                        "high": None,
                        "low": None,
                        "volume": None,
                        "trade_date": last_rec.get("trade_date"),
                        "source": "tushare_fund",
                    }
                    if _apply_quote(quote):
                        return True
            return False

        # 加密货币：Binance -> CoinGecko -> 本地缓存 多级兜底
        if holding.market == "加密货币":
            # 先查 coingecko_id 用于 fallback
            from ..models.market import CryptoAsset, CryptoLatestQuote
            asset = self.db.query(CryptoAsset).filter(
                CryptoAsset.symbol == holding.symbol, CryptoAsset.is_active == True
            ).first()
            coingecko_id = asset.coingecko_id if asset else None

            # 1. 外部实时接口（Binance / CoinGecko）
            quote = fetch_crypto_quote(holding.symbol, coingecko_id=coingecko_id)
            if _apply_quote(quote):
                return True

            # 2. 最后一道防线：本地缓存 crypto_latest_quotes
            if coingecko_id:
                cached = self.db.query(CryptoLatestQuote).filter(
                    CryptoLatestQuote.coingecko_id == coingecko_id
                ).first()
                if cached and cached.price_usd:
                    from datetime import date
                    quote = {
                        "symbol": holding.symbol,
                        "market": "加密货币",
                        "close": round(float(cached.price_usd), 4),
                        "prev_close": None,
                        "open": None,
                        "high": None,
                        "low": None,
                        "volume": round(float(cached.volume_24h_usd), 2) if cached.volume_24h_usd else None,
                        "trade_date": date.today(),
                        "source": f"cache:{cached.source or 'unknown'}",
                        "change_percent": round(float(cached.change_24h_pct), 2) if cached.change_24h_pct else None,
                    }
                    if _apply_quote(quote):
                        return True
            return False

        # A股：akshare -> tushare
        quote = fetch_akshare_daily_quote(holding.symbol, holding.market)
        if _apply_quote(quote):
            return True
        if ts_code:
            try:
                end = date.today().strftime("%Y%m%d")
                start = (date.today() - timedelta(days=5)).strftime("%Y%m%d")
                frame = self._get_daily_api_for_market(holding.market)(ts_code=ts_code, start_date=start, end_date=end)
                records = _dataframe_to_records(frame)
            except Exception:
                records = []
            if records:
                last_rec = records[0]  # tushare 返回降序，第一条是最新
                quote = {
                    "close": last_rec.get("close"),
                    "prev_close": last_rec.get("pre_close"),
                    "open": last_rec.get("open"),
                    "high": last_rec.get("high"),
                    "low": last_rec.get("low"),
                    "volume": last_rec.get("vol"),
                    "trade_date": last_rec.get("trade_date"),
                    "source": "tushare",
                }
                if _apply_quote(quote):
                    return True
        return False

    def archive_holdings_to_snapshots(self, markets: list[str] | None = None) -> dict[str, Any]:
        """
        在更新 holdings 之前，先把当前持仓状态归档到历史表。
        holding_daily_snapshots 的 trade_date = holding.trade_date。
        portfolio_daily_snapshots 的 snapshot_date = 该 portfolio 下 holdings 的 trade_date 最大值。
        markets: 只归档指定市场的 holding；None 表示全部。
        返回包含 counts 和明细 id 列表的字典。
        """
        portfolios = self.db.scalars(select(Portfolio)).all()
        portfolio_snapshot_count = 0
        holding_snapshot_count = 0
        archived_portfolios: list[dict[str, Any]] = []
        archived_holdings: list[dict[str, Any]] = []

        for portfolio in portfolios:
            holdings = list(portfolio.holdings)
            if markets:
                holdings = [h for h in holdings if h.market in markets]
            if not holdings:
                continue

            total_market_value = 0.0
            total_cost = 0.0
            daily_pnl = 0.0
            total_pnl = 0.0
            holdings_data: list[dict] = []
            has_archived_holding = False

            for holding in holdings:
                close_price = holding.manual_latest_price or holding.cost_price
                prev_close = holding.manual_prev_close or close_price
                quantity = max(holding.quantity, 0)
                mv = quantity * close_price
                cost = quantity * holding.cost_price
                pnl_total = mv - cost
                pnl_daily = (close_price - prev_close) * quantity

                total_market_value += mv
                total_cost += cost
                daily_pnl += pnl_daily
                total_pnl += pnl_total

                # 快照日期使用 holding 当前的 trade_date；若为空则跳过归档（说明还没初始化过）
                hs_trade_date = holding.trade_date
                if not hs_trade_date:
                    continue

                hs = self.db.scalar(
                    select(HoldingDailySnapshot).where(
                        HoldingDailySnapshot.holding_id == holding.id,
                        HoldingDailySnapshot.trade_date == hs_trade_date,
                    )
                )
                if not hs:
                    hs = HoldingDailySnapshot(
                        portfolio_id=portfolio.id,
                        holding_id=holding.id,
                        symbol=holding.symbol,
                        trade_date=hs_trade_date,
                    )
                    self.db.add(hs)
                hs.quantity = holding.quantity
                hs.cost_price = holding.cost_price
                hs.close_price = close_price
                hs.market_value = round(mv, 2)
                hs.position_ratio = 0.0
                hs.daily_pnl = round(pnl_daily, 2)
                hs.total_pnl = round(pnl_total, 2)
                holding_snapshot_count += 1
                holdings_data.append({"hs": hs, "mv": mv})
                archived_holdings.append({
                    "holding_id": holding.id,
                    "symbol": holding.symbol,
                    "name": holding.name,
                    "trade_date": str(hs_trade_date),
                    "table": "holding_daily_snapshots",
                })
                has_archived_holding = True

            if not has_archived_holding:
                continue

            for item in holdings_data:
                item["hs"].position_ratio = round(item["mv"] / total_market_value, 4) if total_market_value else 0.0

            holdings_sorted = sorted(holdings_data, key=lambda x: x["mv"], reverse=True)
            top1_ratio = holdings_sorted[0]["hs"].position_ratio if holdings_sorted else 0.0
            top3_ratio = sum(h["hs"].position_ratio for h in holdings_sorted[:3]) if holdings_sorted else 0.0

            risk_score = 18
            if top1_ratio >= 0.35:
                risk_score += 18
            if top3_ratio >= 0.65:
                risk_score += 16
            risk_score = min(96, risk_score)

            # portfolio 快照日期取该组合下 holdings trade_date 的最大值（通常应一致）
            portfolio_snapshot_date = max(
                (h.trade_date for h in holdings if h.trade_date),
                default=date.today(),
            )

            ps = self.db.scalar(
                select(PortfolioDailySnapshot).where(
                    PortfolioDailySnapshot.portfolio_id == portfolio.id,
                    PortfolioDailySnapshot.snapshot_date == portfolio_snapshot_date,
                )
            )
            if not ps:
                ps = PortfolioDailySnapshot(portfolio_id=portfolio.id, snapshot_date=portfolio_snapshot_date)
                self.db.add(ps)
            ps.total_market_value = round(total_market_value, 2)
            ps.total_cost = round(total_cost, 2)
            ps.daily_pnl = round(daily_pnl, 2)
            ps.total_pnl = round(total_pnl, 2)
            ps.total_return = round(total_pnl / total_cost, 4) if total_cost else 0.0
            ps.risk_score = risk_score
            ps.concentration_top1 = round(top1_ratio, 4)
            ps.concentration_top3 = round(top3_ratio, 4)
            ps.summary = "归档快照"
            portfolio_snapshot_count += 1
            archived_portfolios.append({
                "portfolio_id": portfolio.id,
                "name": portfolio.name,
                "snapshot_date": str(portfolio_snapshot_date),
                "table": "portfolio_daily_snapshots",
            })

        self.db.commit()
        return {
            "portfolio_snapshots": portfolio_snapshot_count,
            "holding_snapshots": holding_snapshot_count,
            "archived_portfolios": archived_portfolios,
            "archived_holdings": archived_holdings,
        }

    def _calc_benchmark_return_pct(self, portfolio: Portfolio, snapshot_date: date) -> float | None:
        """计算组合基准从最早持仓日到 snapshot_date 的累计收益率。从 price_snapshots 读取基准数据。"""
        if not portfolio.benchmark:
            return None

        bm = self.db.scalar(
            select(BenchmarkInfo).where(
                BenchmarkInfo.name == portfolio.benchmark,
                BenchmarkInfo.is_active == True,
            )
        )
        if not bm:
            return None

        # 找组合最早持仓买入日
        earliest_buy_date: date | None = None
        for h in portfolio.holdings:
            if h.buy_date and (earliest_buy_date is None or h.buy_date < earliest_buy_date):
                earliest_buy_date = h.buy_date
        if not earliest_buy_date:
            earliest_buy_date = snapshot_date

        # 从 price_snapshots 找基准起始收盘价
        start_quote = self.db.scalar(
            select(PriceSnapshot)
            .where(
                PriceSnapshot.symbol == bm.symbol,
                PriceSnapshot.market == bm.market,
                PriceSnapshot.trade_date >= earliest_buy_date,
                PriceSnapshot.close_price.isnot(None),
            )
            .order_by(PriceSnapshot.trade_date.asc())
            .limit(1)
        )
        if not start_quote or not start_quote.close_price:
            return None

        # 从 price_snapshots 找 snapshot_date 的基准收盘价
        end_quote = self.db.scalar(
            select(PriceSnapshot)
            .where(
                PriceSnapshot.symbol == bm.symbol,
                PriceSnapshot.market == bm.market,
                PriceSnapshot.trade_date <= snapshot_date,
                PriceSnapshot.close_price.isnot(None),
            )
            .order_by(PriceSnapshot.trade_date.desc())
            .limit(1)
        )
        if not end_quote or not end_quote.close_price:
            return None

        if start_quote.close_price == 0:
            return None

        return round((float(end_quote.close_price) / float(start_quote.close_price) - 1) * 100, 4)

    def _get_latest_price_from_snapshot(self, symbol: str, market: str) -> dict[str, Any] | None:
        """从 price_snapshots 查询该 symbol+market 最新交易日的行情。"""
        from ..models import PriceSnapshot
        row = self.db.scalar(
            select(PriceSnapshot)
            .where(PriceSnapshot.symbol == symbol, PriceSnapshot.market == market)
            .order_by(PriceSnapshot.trade_date.desc())
            .limit(1)
        )
        if not row:
            return None
        return {
            "close_price": row.close_price,
            "prev_close": row.prev_close or row.close_price,
            "trade_date": row.trade_date,
        }

    def build_latest_snapshots(self, markets: list[str] | None = None) -> dict[str, Any]:
        """基于 price_snapshots 最新价格和 trade_date，生成 portfolio/holding 快照。返回 counts 和明细。
        markets: 只生成指定市场的 holding 快照；None 表示全部。
        """
        from ..models import PriceSnapshot

        portfolios = self.db.scalars(select(Portfolio)).all()
        portfolio_snapshot_count = 0
        holding_snapshot_count = 0
        snapshot_portfolios: list[dict[str, Any]] = []
        snapshot_holdings: list[dict[str, Any]] = []

        for portfolio in portfolios:
            holdings = list(portfolio.holdings)
            if markets:
                holdings = [h for h in holdings if h.market in markets]
            if not holdings:
                continue

            # 从 price_snapshots 取每个 holding 的最新价格
            holding_prices: list[dict[str, Any]] = []
            for h in holdings:
                price_info = self._get_latest_price_from_snapshot(h.symbol, h.market)
                if price_info:
                    holding_prices.append({"holding": h, **price_info})

            if not holding_prices:
                continue

            # 统一快照日期取该组合下 price_snapshots trade_date 的最大值
            snapshot_date = max(p["trade_date"] for p in holding_prices)

            total_market_value = 0.0
            total_cost = 0.0
            daily_pnl = 0.0
            total_pnl = 0.0
            holdings_data: list[dict] = []

            for p in holding_prices:
                h = p["holding"]
                close_price = p["close_price"]
                prev_close = p["prev_close"] or close_price
                quantity = max(h.quantity, 0)
                mv = quantity * close_price
                cost = quantity * h.cost_price
                pnl_total = mv - cost
                pnl_daily = (close_price - prev_close) * quantity

                total_market_value += mv
                total_cost += cost
                daily_pnl += pnl_daily
                total_pnl += pnl_total

                hs = self.db.scalar(
                    select(HoldingDailySnapshot).where(
                        HoldingDailySnapshot.holding_id == h.id,
                        HoldingDailySnapshot.trade_date == snapshot_date,
                    )
                )
                if not hs:
                    hs = HoldingDailySnapshot(
                        portfolio_id=portfolio.id,
                        holding_id=h.id,
                        symbol=h.symbol,
                        trade_date=snapshot_date,
                    )
                    self.db.add(hs)
                hs.quantity = h.quantity
                hs.cost_price = h.cost_price
                hs.close_price = close_price
                hs.market_value = round(mv, 2)
                hs.position_ratio = 0.0
                hs.daily_pnl = round(pnl_daily, 2)
                hs.total_pnl = round(pnl_total, 2)
                holding_snapshot_count += 1
                holdings_data.append({"hs": hs, "mv": mv})
                snapshot_holdings.append({
                    "holding_id": h.id,
                    "symbol": h.symbol,
                    "name": h.name,
                    "trade_date": str(snapshot_date),
                    "close_price": close_price,
                    "table": "holding_daily_snapshots",
                })

            for item in holdings_data:
                item["hs"].position_ratio = round(item["mv"] / total_market_value, 4) if total_market_value else 0.0

            holdings_sorted = sorted(holdings_data, key=lambda x: x["mv"], reverse=True)
            top1_ratio = holdings_sorted[0]["hs"].position_ratio if holdings_sorted else 0.0
            top3_ratio = sum(h["hs"].position_ratio for h in holdings_sorted[:3]) if holdings_sorted else 0.0

            risk_score = 18
            if top1_ratio >= 0.35:
                risk_score += 18
            if top3_ratio >= 0.65:
                risk_score += 16
            risk_score = min(96, risk_score)

            ps = self.db.scalar(
                select(PortfolioDailySnapshot).where(
                    PortfolioDailySnapshot.portfolio_id == portfolio.id,
                    PortfolioDailySnapshot.snapshot_date == snapshot_date,
                )
            )
            if not ps:
                ps = PortfolioDailySnapshot(portfolio_id=portfolio.id, snapshot_date=snapshot_date)
                self.db.add(ps)
            ps.total_market_value = round(total_market_value, 2)
            ps.total_cost = round(total_cost, 2)
            ps.daily_pnl = round(daily_pnl, 2)
            ps.total_pnl = round(total_pnl, 2)
            ps.total_return = round(total_pnl / total_cost, 4) if total_cost else 0.0
            ps.benchmark_return_pct = self._calc_benchmark_return_pct(portfolio, snapshot_date)
            ps.risk_score = risk_score
            ps.concentration_top1 = round(top1_ratio, 4)
            ps.concentration_top3 = round(top3_ratio, 4)
            ps.summary = "自动快照"
            portfolio_snapshot_count += 1
            snapshot_portfolios.append({
                "portfolio_id": portfolio.id,
                "name": portfolio.name,
                "snapshot_date": str(snapshot_date),
                "total_market_value": round(total_market_value, 2),
                "table": "portfolio_daily_snapshots",
            })

        self.db.commit()
        return {
            "portfolio_snapshots": portfolio_snapshot_count,
            "holding_snapshots": holding_snapshot_count,
            "snapshot_portfolios": snapshot_portfolios,
            "snapshot_holdings": snapshot_holdings,
        }

    # ------------------------------------------------------------------
    # Benchmark sync
    # ------------------------------------------------------------------

    def init_benchmark_info(self) -> int:
        """从 BENCHMARK_SYMBOL_MAP 初始化 benchmark_info 表，返回插入/更新的条数。"""
        count = 0
        for name, meta in BENCHMARK_SYMBOL_MAP.items():
            existing = self.db.scalar(select(BenchmarkInfo).where(BenchmarkInfo.symbol == meta["tushare"]))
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
                self.db.add(bm)
            count += 1
        self.db.commit()
        return count

    def _clean_float(self, value: Any) -> float | None:
        import math
        if value is None:
            return None
        try:
            f = float(value)
            if math.isnan(f):
                return None
            return f
        except Exception:
            return None

    def _clean_int(self, value: Any) -> int | None:
        if value is None:
            return None
        try:
            f = float(value)
            import math
            if math.isnan(f):
                return None
            return int(f)
        except Exception:
            return None

    def _sync_single_benchmark_via_yfinance(self, benchmark: BenchmarkInfo, days: int = 30, latest_only: bool = False) -> dict[str, Any]:
        """用 yfinance.Ticker 下载单个基准指数行情，返回统计。latest_only=True 时只同步最近一个交易日。"""
        import yfinance as yf
        import time

        if not benchmark.yahoo_symbol:
            return {"status": "skipped", "reason": "无 yahoo_symbol"}

        try:
            ticker = yf.Ticker(benchmark.yahoo_symbol)
            df = ticker.history(period=f"{days}d", interval="1d", auto_adjust=True)
            if df is None or df.empty:
                return {"status": "skipped", "reason": "无数据"}
            if latest_only:
                df = df.tail(1)
        except Exception as exc:
            return {"status": "error", "error": str(exc)}

        inserted = 0
        updated = 0

        for idx, row in df.iterrows():
            trade_date = idx.date() if hasattr(idx, "date") else _parse_date(str(idx))
            if not trade_date:
                continue

            close_price = self._clean_float(row.get("Close"))
            if close_price is None:
                continue

            open_price = self._clean_float(row.get("Open"))
            high_price = self._clean_float(row.get("High"))
            low_price = self._clean_float(row.get("Low"))
            volume = self._clean_int(row.get("Volume"))

            # 计算 pre_close 和 pct_chg
            loc = df.index.get_loc(idx)
            pre_close = None
            pct_chg = None
            if loc > 0:
                prev_close = self._clean_float(df.iloc[loc - 1].get("Close"))
                if prev_close:
                    pre_close = prev_close
                    pct_chg = round((close_price - pre_close) / pre_close * 100, 4)

            existing = self.db.scalar(
                select(BenchmarkQuote).where(
                    BenchmarkQuote.benchmark_id == benchmark.id,
                    BenchmarkQuote.trade_date == trade_date,
                )
            )
            if existing:
                existing.open_price = open_price
                existing.high_price = high_price
                existing.low_price = low_price
                existing.close_price = close_price
                existing.pre_close_price = pre_close
                existing.pct_chg = pct_chg
                existing.volume = volume
                existing.source = "yfinance"
                updated += 1
            else:
                bq = BenchmarkQuote(
                    benchmark_id=benchmark.id,
                    trade_date=trade_date,
                    open_price=open_price,
                    high_price=high_price,
                    low_price=low_price,
                    close_price=close_price,
                    pre_close_price=pre_close,
                    pct_chg=pct_chg,
                    volume=volume,
                    source="yfinance",
                )
                self.db.add(bq)
                inserted += 1

            # 同步写入 price_snapshots
            ps_rec = {
                "symbol": benchmark.symbol,
                "market": benchmark.market,
                "trade_date": trade_date,
                "open_price": open_price,
                "close_price": close_price,
                "high_price": high_price,
                "low_price": low_price,
                "prev_close": pre_close,
                "change_percent": pct_chg,
                "volume": volume,
                "quote_source": "yfinance",
            }
            self.market_repo.bulk_upsert_price_snapshots([ps_rec])

        return {"status": "success", "inserted": inserted, "updated": updated}

    def _sync_single_benchmark_via_akshare(self, benchmark: BenchmarkInfo, days: int = 30, latest_only: bool = False) -> dict[str, Any]:
        """用 akshare 下载单个 A 股基准指数行情，返回统计。latest_only=True 时只同步最近一个交易日。"""
        import akshare as ak
        from datetime import datetime, timedelta
        from ..models import utcnow

        # A 股指数代码映射：sh000300 / sz399006
        symbol = benchmark.symbol
        if ".SH" in symbol:
            ak_symbol = "sh" + symbol.split(".")[0]
        elif ".SZ" in symbol:
            ak_symbol = "sz" + symbol.split(".")[0]
        else:
            ak_symbol = symbol

        end = utcnow().date()
        start = (utcnow() - timedelta(days=days + 5)).date()

        try:
            df = ak.stock_zh_index_daily(symbol=ak_symbol)
            if df is None or df.empty:
                return {"status": "skipped", "reason": "无数据"}
            # date 列是字符串 YYYY-MM-DD，转成 date 后过滤
            df["_date"] = df["date"].apply(lambda x: datetime.strptime(str(x), "%Y-%m-%d").date())
            df = df[df["_date"] >= start]
            df = df[df["_date"] <= end]
            df = df.sort_values("_date").reset_index(drop=True)
            if latest_only:
                df = df.tail(1).reset_index(drop=True)
        except Exception as exc:
            return {"status": "error", "error": str(exc)}

        inserted = 0
        updated = 0

        for idx, row in df.iterrows():
            trade_date = row.get("_date")
            if not trade_date:
                continue

            close_price = self._clean_float(row.get("close"))
            if close_price is None:
                continue

            open_price = self._clean_float(row.get("open"))
            high_price = self._clean_float(row.get("high"))
            low_price = self._clean_float(row.get("low"))
            volume = self._clean_int(row.get("volume"))

            pre_close = None
            pct_chg = None
            if idx > 0:
                prev_close = self._clean_float(df.iloc[idx - 1].get("close"))
                if prev_close:
                    pre_close = prev_close
                    pct_chg = round((close_price - pre_close) / pre_close * 100, 4)
            elif latest_only:
                # 只同步最近一天时，从数据库查前一天的 close 作为 pre_close
                from sqlalchemy import select
                prev = self.db.scalars(
                    select(BenchmarkQuote)
                    .where(BenchmarkQuote.benchmark_id == benchmark.id)
                    .where(BenchmarkQuote.trade_date < trade_date)
                    .order_by(BenchmarkQuote.trade_date.desc())
                    .limit(1)
                ).first()
                if prev and prev.close_price:
                    pre_close = float(prev.close_price)
                    pct_chg = round((close_price - pre_close) / pre_close * 100, 4)

            existing = self.db.scalar(
                select(BenchmarkQuote).where(
                    BenchmarkQuote.benchmark_id == benchmark.id,
                    BenchmarkQuote.trade_date == trade_date,
                )
            )
            if existing:
                existing.open_price = open_price
                existing.high_price = high_price
                existing.low_price = low_price
                existing.close_price = close_price
                existing.pre_close_price = pre_close
                existing.pct_chg = pct_chg
                existing.volume = volume
                existing.source = "akshare"
                updated += 1
            else:
                bq = BenchmarkQuote(
                    benchmark_id=benchmark.id,
                    trade_date=trade_date,
                    open_price=open_price,
                    high_price=high_price,
                    low_price=low_price,
                    close_price=close_price,
                    pre_close_price=pre_close,
                    pct_chg=pct_chg,
                    volume=volume,
                    source="akshare",
                )
                self.db.add(bq)
                inserted += 1

            # 同步写入 price_snapshots
            ps_rec = {
                "symbol": benchmark.symbol,
                "market": benchmark.market,
                "trade_date": trade_date,
                "open_price": open_price,
                "close_price": close_price,
                "high_price": high_price,
                "low_price": low_price,
                "prev_close": pre_close,
                "change_percent": pct_chg,
                "volume": volume,
                "quote_source": "akshare",
            }
            self.market_repo.bulk_upsert_price_snapshots([ps_rec])

        return {"status": "success", "inserted": inserted, "updated": updated}

    def sync_benchmark_quotes(self, days: int = 30, markets: list[str] | None = None, latest_only: bool = False) -> dict[str, Any]:
        """
        逐个下载活跃基准指数最近 N 天日线，写入 benchmark_quotes / price_snapshots。
        A 股用 akshare，港股/美股用 yfinance（逐个下载避免 rate limit）。
        markets: 指定市场列表过滤，如 ["A股", "基金"]；None 表示全部活跃基准。
        latest_only: True 时只同步最近一个交易日。
        返回同步统计，含每条基准的明细。
        """
        import time

        query = select(BenchmarkInfo).where(BenchmarkInfo.is_active == True)
        if markets:
            query = query.where(BenchmarkInfo.market.in_(markets))
        benchmarks = self.db.scalars(query).all()
        if not benchmarks:
            return {"status": "skipped", "reason": "无活跃基准指数，请先执行 init_benchmark_info()"}

        total_inserted = 0
        total_updated = 0
        errors: list[str] = []
        benchmark_details: list[dict[str, Any]] = []

        for bm in benchmarks:
            if bm.market == "A股":
                result = self._sync_single_benchmark_via_akshare(bm, days=days, latest_only=latest_only)
            else:
                result = self._sync_single_benchmark_via_yfinance(bm, days=days, latest_only=latest_only)
                time.sleep(1.5)  # 避免 yfinance rate limit

            if result.get("status") == "success":
                total_inserted += result.get("inserted", 0)
                total_updated += result.get("updated", 0)
                benchmark_details.append({
                    "symbol": bm.symbol,
                    "name": bm.name,
                    "market": bm.market,
                    "inserted": result.get("inserted", 0),
                    "updated": result.get("updated", 0),
                    "tables": ["benchmark_quotes", "price_snapshots"],
                })
            else:
                err_msg = result.get("reason") or result.get("error") or "unknown"
                errors.append(f"{bm.name}({bm.yahoo_symbol or bm.symbol}): {err_msg}")
                benchmark_details.append({
                    "symbol": bm.symbol,
                    "name": bm.name,
                    "market": bm.market,
                    "inserted": 0,
                    "updated": 0,
                    "error": err_msg,
                })

        self.db.commit()
        return {
            "status": "success",
            "symbols": len(benchmarks),
            "inserted": total_inserted,
            "updated": total_updated,
            "errors": errors,
            "benchmark_details": benchmark_details,
        }

    def run_post_market_sync(self) -> dict[str, Any]:
        """
        盘后定时任务入口：
        1. 先归档当前持仓到历史快照
        2. 逐条刷新持仓行情（直接调接口获取最近交易日数据）
        3. 同步基准指数行情
        4. 生成最新 portfolio/holding 快照
        """
        # 1) 归档
        archive_counts = self.archive_holdings_to_snapshots()

        # 2) 逐条刷新持仓行情
        holdings = self.db.scalars(select(Holding)).all()
        updated = 0
        for holding in holdings:
            old_date = holding.trade_date
            ok = self.backfill_holding_price(holding)
            if ok and holding.trade_date != old_date:
                updated += 1

        # 3) 同步基准指数行情（失败不阻塞整体流程）
        benchmark_result: dict[str, Any] = {"status": "skipped"}
        try:
            benchmark_result = self.sync_benchmark_quotes(days=30)
        except Exception as exc:
            benchmark_result = {"status": "error", "error": str(exc)}

        # 4) 生成最新快照
        snapshot_counts = self.build_latest_snapshots()

        return {
            "status": "success",
            "archive": archive_counts,
            "holdings_updated": updated,
            "benchmark": benchmark_result,
            "snapshots": snapshot_counts,
        }
