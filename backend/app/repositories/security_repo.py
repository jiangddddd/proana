from __future__ import annotations

from datetime import date, datetime
from typing import Type

from sqlalchemy import case, delete, or_, select
from sqlalchemy.orm import Session

from ..models import (
    ASharePublicFund,
    AShareSecurity,
    HKStockSecurity,
    Security,
    SecurityIndustryMap,
    USStockSecurity,
)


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


def _is_missing(value) -> bool:
    if value in (None, "", "None", "nan", "NaN", "NaT"):
        return True
    text = str(value).strip()
    return text in {"", "None", "nan", "NaN", "NaT"}


def _clean_text(value) -> str:
    if _is_missing(value):
        return ""
    return str(value).strip()


def _clean_optional_text(value):
    text = _clean_text(value)
    return text or None


def _normalize_market_security_code(market: str, code: str) -> str:
    raw_code = _clean_text(code)
    if not raw_code:
        return ""
    base = raw_code.split(".")[0].upper()
    if market == "港股":
        return base.zfill(5)
    return base


class SecurityRepository:
    def __init__(self, db: Session):
        self.db = db

    def bulk_upsert_securities(self, records: list[dict]) -> int:
        if not records:
            return 0

        ts_codes = [_clean_text(item.get("ts_code")) for item in records if not _is_missing(item.get("ts_code"))]
        existing = {
            item.ts_code: item
            for item in self.db.scalars(select(Security).where(Security.ts_code.in_(ts_codes))).all()
        }

        affected = 0
        for payload in records:
            ts_code = _clean_text(payload.get("ts_code"))
            if not ts_code:
                continue

            item = existing.get(ts_code)
            if not item:
                item = Security(
                    ts_code=ts_code,
                    symbol=_clean_text(payload.get("symbol")),
                    sec_name=_clean_text(payload.get("name") or payload.get("sec_name") or payload.get("enname")),
                )
                self.db.add(item)
                existing[ts_code] = item

            item.symbol = _clean_text(payload.get("symbol") or item.symbol)
            item.sec_name = _clean_text(payload.get("name") or payload.get("sec_name") or payload.get("enname") or item.sec_name)
            item.fullname = _clean_optional_text(payload.get("fullname"))
            item.enname = _clean_optional_text(payload.get("enname"))
            item.cnspell = _clean_optional_text(payload.get("cnspell"))
            item.market = _clean_optional_text(payload.get("market"))
            item.exchange = _clean_optional_text(payload.get("exchange"))
            item.area = _clean_optional_text(payload.get("area"))
            item.industry = _clean_optional_text(payload.get("industry"))
            item.curr_type = _clean_optional_text(payload.get("curr_type"))
            item.list_status = _clean_text(payload.get("list_status") or item.list_status or "L")
            item.list_date = _parse_date(payload.get("list_date"))
            item.delist_date = _parse_date(payload.get("delist_date"))
            item.is_hs = _clean_optional_text(payload.get("is_hs"))
            item.act_name = _clean_optional_text(payload.get("act_name"))
            item.act_ent_type = _clean_optional_text(payload.get("act_ent_type"))
            item.asset_type = _clean_text(payload.get("asset_type") or item.asset_type or "stock")
            item.is_active = 1 if item.list_status == "L" else 0
            item.source = _clean_text(payload.get("source") or "tushare")
            affected += 1

        self.db.flush()
        return affected

    def _load_existing_by_ts_code(self, model: Type, ts_codes: list[str]) -> dict[str, object]:
        if not ts_codes:
            return {}
        return {
            item.ts_code: item
            for item in self.db.scalars(select(model).where(model.ts_code.in_(ts_codes))).all()
        }

    @staticmethod
    def _symbol_from_payload(payload: dict) -> str:
        symbol = _clean_text(payload.get("symbol"))
        if symbol:
            return symbol
        ts_code = _clean_text(payload.get("ts_code"))
        return ts_code.split(".")[0] if "." in ts_code else ts_code

    @staticmethod
    def _display_name_from_payload(payload: dict) -> str:
        return _clean_text(payload.get("name") or payload.get("sec_name") or payload.get("fund_name") or payload.get("enname"))

    def _bulk_upsert_equity_master(
        self,
        model: Type,
        records: list[dict],
        *,
        include_a_share_fields: bool = False,
        industry_field_names: tuple[str, ...] = ("industry",),
    ) -> int:
        if not records:
            return 0

        ts_codes = [_clean_text(item.get("ts_code")) for item in records if not _is_missing(item.get("ts_code"))]
        existing = self._load_existing_by_ts_code(model, ts_codes)

        affected = 0
        for payload in records:
            ts_code = _clean_text(payload.get("ts_code"))
            if not ts_code:
                continue

            item = existing.get(ts_code)
            if not item:
                item = model(
                    ts_code=ts_code,
                    symbol=self._symbol_from_payload(payload),
                    sec_name=self._display_name_from_payload(payload),
                )
                self.db.add(item)
                existing[ts_code] = item

            item.symbol = self._symbol_from_payload(payload) or item.symbol
            item.sec_name = self._display_name_from_payload(payload) or item.sec_name
            item.fullname = _clean_optional_text(payload.get("fullname")) or getattr(item, "fullname", None)
            item.enname = _clean_optional_text(payload.get("enname")) or getattr(item, "enname", None)
            item.cnspell = _clean_optional_text(payload.get("cnspell")) or getattr(item, "cnspell", None)
            item.market = _clean_optional_text(payload.get("market")) or getattr(item, "market", None)
            item.exchange = _clean_optional_text(payload.get("exchange")) or getattr(item, "exchange", None)
            item.area = _clean_optional_text(payload.get("area")) or getattr(item, "area", None)
            item.industry = (
                next((_clean_optional_text(payload.get(field_name)) for field_name in industry_field_names if _clean_optional_text(payload.get(field_name))), None)
                or getattr(item, "industry", None)
            )
            item.curr_type = _clean_optional_text(payload.get("curr_type")) or getattr(item, "curr_type", None)
            item.list_status = _clean_text(payload.get("list_status") or getattr(item, "list_status", None) or "L")
            item.list_date = _parse_date(payload.get("list_date")) or getattr(item, "list_date", None)
            item.delist_date = _parse_date(payload.get("delist_date")) or getattr(item, "delist_date", None)
            if include_a_share_fields:
                item.is_hs = _clean_optional_text(payload.get("is_hs")) or getattr(item, "is_hs", None)
                item.act_name = _clean_optional_text(payload.get("act_name")) or getattr(item, "act_name", None)
                item.act_ent_type = _clean_optional_text(payload.get("act_ent_type")) or getattr(item, "act_ent_type", None)
            item.source = _clean_text(payload.get("source") or "tushare")
            affected += 1

        self.db.flush()
        return affected

    def bulk_upsert_a_share_securities(self, records: list[dict]) -> int:
        return self._bulk_upsert_equity_master(AShareSecurity, records, include_a_share_fields=True)

    def bulk_upsert_hk_stock_securities(self, records: list[dict]) -> int:
        return self._bulk_upsert_equity_master(HKStockSecurity, records, industry_field_names=("industry", "market"))

    def bulk_upsert_us_stock_securities(self, records: list[dict]) -> int:
        return self._bulk_upsert_equity_master(USStockSecurity, records, industry_field_names=("industry", "classify"))

    def bulk_upsert_cn_public_funds(self, records: list[dict]) -> int:
        if not records:
            return 0

        ts_codes = [_clean_text(item.get("ts_code")) for item in records if not _is_missing(item.get("ts_code"))]
        existing = self._load_existing_by_ts_code(ASharePublicFund, ts_codes)

        affected = 0
        for payload in records:
            ts_code = _clean_text(payload.get("ts_code"))
            if not ts_code:
                continue

            item = existing.get(ts_code)
            if not item:
                item = ASharePublicFund(
                    ts_code=ts_code,
                    symbol=self._symbol_from_payload(payload),
                    fund_name=self._display_name_from_payload(payload),
                )
                self.db.add(item)
                existing[ts_code] = item

            item.symbol = self._symbol_from_payload(payload) or item.symbol
            item.fund_name = self._display_name_from_payload(payload) or item.fund_name
            item.management = _clean_optional_text(payload.get("management")) or getattr(item, "management", None)
            item.custodian = _clean_optional_text(payload.get("custodian")) or getattr(item, "custodian", None)
            item.fund_type = _clean_optional_text(payload.get("fund_type") or payload.get("type")) or getattr(item, "fund_type", None)
            item.invest_type = _clean_optional_text(payload.get("invest_type")) or getattr(item, "invest_type", None)
            benchmark_text = _clean_optional_text(payload.get("benchmark")) or ""
            item.benchmark = benchmark_text[:255] or getattr(item, "benchmark", None)
            item.status = _clean_optional_text(payload.get("status")) or getattr(item, "status", None)
            item.market = _clean_optional_text(payload.get("market")) or getattr(item, "market", None)
            item.exchange = _clean_optional_text(payload.get("exchange")) or getattr(item, "exchange", None)
            item.list_date = _parse_date(payload.get("list_date")) or getattr(item, "list_date", None)
            item.issue_date = _parse_date(payload.get("issue_date")) or _parse_date(payload.get("found_date")) or getattr(item, "issue_date", None)
            item.due_date = _parse_date(payload.get("due_date")) or getattr(item, "due_date", None)
            item.delist_date = _parse_date(payload.get("delist_date")) or getattr(item, "delist_date", None)
            item.source = _clean_text(payload.get("source") or "tushare")
            affected += 1

        self.db.flush()
        return affected

    def replace_security_industry_map(self, market: str, industry_source: str, records: list[dict]) -> int:
        normalized_market = _clean_text(market)
        normalized_source = _clean_text(industry_source)
        if not normalized_market or not normalized_source:
            return 0

        self.db.execute(
            delete(SecurityIndustryMap).where(
                SecurityIndustryMap.market == normalized_market,
                SecurityIndustryMap.industry_source == normalized_source,
            )
        )

        seen: set[tuple[str, str, str, str]] = set()
        affected = 0
        for payload in records:
            code = _normalize_market_security_code(normalized_market, payload.get("code") or payload.get("con_code") or "")
            industry_code = _clean_text(payload.get("industry_code"))
            industry_name = _clean_text(payload.get("industry_name"))
            if not code or not industry_code or not industry_name:
                continue
            unique_key = (normalized_market, code, normalized_source, industry_code)
            if unique_key in seen:
                continue
            seen.add(unique_key)
            self.db.add(
                SecurityIndustryMap(
                    market=normalized_market,
                    code=code,
                    industry_source=normalized_source,
                    industry_code=industry_code,
                    industry_name=industry_name,
                )
            )
            affected += 1

        self.db.flush()
        return affected

    def get_industry_map_by_codes(self, market: str, codes: list[str], industry_source: str = "ths") -> dict[str, str]:
        normalized_market = _clean_text(market)
        normalized_source = _clean_text(industry_source)
        normalized_codes = [_normalize_market_security_code(normalized_market, code) for code in codes if _clean_text(code)]
        if not normalized_market or not normalized_source or not normalized_codes:
            return {}

        rows = self.db.scalars(
            select(SecurityIndustryMap)
            .where(
                SecurityIndustryMap.market == normalized_market,
                SecurityIndustryMap.industry_source == normalized_source,
                SecurityIndustryMap.code.in_(normalized_codes),
            )
            .order_by(SecurityIndustryMap.code.asc(), SecurityIndustryMap.industry_name.asc())
        ).all()

        grouped: dict[str, list[str]] = {}
        for row in rows:
            grouped.setdefault(row.code, [])
            if row.industry_name not in grouped[row.code]:
                grouped[row.code].append(row.industry_name)
        return {code: " / ".join(names) for code, names in grouped.items()}

    def search_master_instruments(self, market: str, keyword: str, limit: int = 8) -> list[dict]:
        from ..models import CryptoAsset

        normalized_market = _clean_text(market)
        normalized_keyword = _clean_text(keyword)
        if not normalized_market or not normalized_keyword:
            return []

        # 加密货币：从 crypto_assets 表搜索
        if normalized_market == "加密货币":
            prefix_pattern = f"{normalized_keyword}%"
            contains_pattern = f"%{normalized_keyword}%"
            rows = self.db.scalars(
                select(CryptoAsset)
                .where(
                    CryptoAsset.is_active == True,
                    or_(
                        CryptoAsset.symbol.like(prefix_pattern),
                        CryptoAsset.name.like(contains_pattern),
                        CryptoAsset.coingecko_id.like(contains_pattern),
                    ),
                )
                .order_by(
                    case(
                        (CryptoAsset.symbol == normalized_keyword, 0),
                        (CryptoAsset.symbol.like(prefix_pattern), 1),
                        else_=2,
                    ),
                    CryptoAsset.market_cap_rank.is_(None).desc(),
                    CryptoAsset.market_cap_rank.asc(),
                )
                .limit(limit)
            ).all()
            results = [
                {
                    "symbol": _clean_text(item.symbol),
                    "ts_code": _clean_text(item.coingecko_id),
                    "name": _clean_text(item.name),
                    "market": normalized_market,
                    "exchange": "",
                    "industry": "",
                    "source": "coingecko",
                }
                for item in rows
            ]
            # 同一个 symbol 只保留第一条（市值排名最高的）
            seen_symbols: set[str] = set()
            deduped: list[dict] = []
            for item in results:
                sym = item["symbol"]
                if sym not in seen_symbols:
                    seen_symbols.add(sym)
                    deduped.append(item)
            return deduped

        model_map = {
            "A股": (AShareSecurity, "sec_name", ["enname"], "industry"),
            "港股": (HKStockSecurity, "sec_name", ["enname"], "industry"),
            "美股": (USStockSecurity, "sec_name", ["enname"], "industry"),
            "基金": (ASharePublicFund, "fund_name", [], "fund_type"),
        }
        target = model_map.get(normalized_market)
        if not target:
            return []

        model, name_field_name, alt_name_field_names, industry_field_name = target
        symbol_field = model.symbol
        ts_code_field = model.ts_code
        name_field = getattr(model, name_field_name)
        alt_name_fields = [getattr(model, field_name) for field_name in alt_name_field_names]

        prefix_pattern = f"{normalized_keyword}%"
        contains_pattern = f"%{normalized_keyword}%"

        filters = [
            symbol_field.like(prefix_pattern),
            ts_code_field.like(prefix_pattern),
            name_field.like(contains_pattern),
        ]
        filters.extend(field.like(contains_pattern) for field in alt_name_fields)

        rows = self.db.scalars(
            select(model)
            .where(or_(*filters))
            .order_by(
                case(
                    (symbol_field == normalized_keyword, 0),
                    (ts_code_field == normalized_keyword, 1),
                    (symbol_field.like(prefix_pattern), 2),
                    (ts_code_field.like(prefix_pattern), 3),
                    else_=4,
                ),
                symbol_field.asc(),
            )
            .limit(limit)
        ).all()

        industry_map = {}
        if normalized_market in {"港股", "美股"}:
            industry_map = self.get_industry_map_by_codes(normalized_market, [_clean_text(item.symbol) for item in rows])

        results: list[dict] = []
        for item in rows:
            name = _clean_text(getattr(item, name_field_name, None))
            if not name:
                for field_name in alt_name_field_names:
                    name = _clean_text(getattr(item, field_name, None))
                    if name:
                        break
            if not name:
                continue

            results.append(
                {
                    "symbol": _clean_text(item.symbol),
                    "ts_code": _clean_text(item.ts_code),
                    "name": name,
                    "market": normalized_market,
                    "exchange": _clean_optional_text(getattr(item, "exchange", None)),
                    "industry": industry_map.get(_clean_text(item.symbol)) or _clean_optional_text(getattr(item, industry_field_name, None)),
                    "source": _clean_optional_text(getattr(item, "source", None)),
                }
            )
        return results

    def get_security_id_map(self, ts_codes: list[str]) -> dict[str, int]:
        if not ts_codes:
            return {}
        rows = self.db.scalars(select(Security).where(Security.ts_code.in_(ts_codes))).all()
        return {item.ts_code: item.id for item in rows}

    def get_active_security_by_symbol_map(self, symbols: list[str]) -> dict[str, Security]:
        if not symbols:
            return {}
        rows = self.db.scalars(
            select(Security)
            .where(Security.symbol.in_(symbols), Security.list_status == "L")
            .order_by(Security.updated_at.desc())
        ).all()
        result: dict[str, Security] = {}
        for item in rows:
            result.setdefault(item.symbol, item)
        return result
