from __future__ import annotations

from sqlalchemy.orm import Session

from ..services.market_data_service import MarketDataService


def run(db: Session, list_status: str = "L", exchange: str = "") -> int:
    service = MarketDataService.from_settings(db)
    return service.sync_security_master(list_status=list_status, exchange=exchange)


def run_a_share(db: Session, list_status: str = "L", exchange: str = "", limit: int | None = None) -> int:
    service = MarketDataService.from_settings(db)
    return service.sync_a_share_security_master(list_status=list_status, exchange=exchange, limit=limit)


def run_hk_stock(db: Session, list_status: str = "L", limit: int | None = None) -> int:
    service = MarketDataService.from_settings(db)
    return service.sync_hk_stock_security_master(list_status=list_status, limit=limit)


def run_us_stock(db: Session, list_status: str = "L", limit: int | None = None) -> int:
    service = MarketDataService.from_settings(db)
    return service.sync_us_stock_security_master(list_status=list_status, limit=limit)


def run_cn_public_fund(db: Session, market: str = "E", status: str = "L", limit: int | None = None) -> int:
    service = MarketDataService.from_settings(db)
    return service.sync_cn_public_fund_master(market=market, status=status, limit=limit)


def run_hk_industry_map(db: Session, index_limit: int | None = None) -> dict[str, int]:
    service = MarketDataService.from_settings(db)
    return service.sync_hk_stock_industry_map(index_limit=index_limit)


def run_us_industry_map(db: Session, index_limit: int | None = None) -> dict[str, int]:
    service = MarketDataService.from_settings(db)
    return service.sync_us_stock_industry_map(index_limit=index_limit)


def run_hk_us_industry_maps(db: Session, index_limit: int | None = None) -> dict[str, dict[str, int]]:
    service = MarketDataService.from_settings(db)
    return service.sync_hk_us_industry_maps(index_limit=index_limit)


def run_all(
    db: Session,
    stock_list_status: str = "L",
    stock_exchange: str = "",
    fund_market: str = "E",
    fund_status: str = "L",
    limit: int | None = None,
) -> dict[str, int]:
    service = MarketDataService.from_settings(db)
    return service.sync_all_market_masters(
        stock_list_status=stock_list_status,
        stock_exchange=stock_exchange,
        fund_market=fund_market,
        fund_status=fund_status,
        limit=limit,
    )

