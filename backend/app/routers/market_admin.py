from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..core.config import settings
from ..database import get_db
from ..repositories.snapshot_repo import SnapshotRepository
from ..security import get_current_user
from ..services.market_data_service import MarketDataService
from ..services.portfolio_snapshot_service import PortfolioSnapshotService

router = APIRouter(prefix="/api/market-admin", tags=["market-admin"])


def _today_text() -> str:
    return date.today().strftime("%Y-%m-%d")


@router.get("/status")
def get_market_sync_status(current_user=Depends(get_current_user)) -> dict:
    return {
        "message": f"hello {current_user.nickname}",
        "tushare_enabled": settings.tushare_enabled,
        "exchange": settings.tushare_exchange,
        "batch_size": settings.tushare_sync_batch_size,
    }


@router.post("/sync/securities")
def sync_securities(
    list_status: str = Query(default="L"),
    exchange: str = Query(default=""),
    limit: int | None = Query(default=None, ge=1, le=5000),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    repo = SnapshotRepository(db)
    job = repo.create_job_log("sync_security_master", payload={"list_status": list_status, "exchange": exchange, "limit": limit})
    try:
        count = MarketDataService.from_settings(db).sync_security_master(list_status=list_status, exchange=exchange, limit=limit)
        repo.finish_job_log(job, "success", rows_affected=count, message="证券主表同步完成")
        db.commit()
        return {"rows_affected": count, "job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/securities/a-share")
def sync_a_share_securities(
    list_status: str = Query(default="L"),
    exchange: str = Query(default=""),
    limit: int | None = Query(default=None, ge=1, le=5000),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    repo = SnapshotRepository(db)
    job = repo.create_job_log(
        "sync_a_share_security_master",
        payload={"list_status": list_status, "exchange": exchange, "limit": limit},
    )
    try:
        count = MarketDataService.from_settings(db).sync_a_share_security_master(
            list_status=list_status,
            exchange=exchange,
            limit=limit,
        )
        repo.finish_job_log(job, "success", rows_affected=count, message="A股基础信息同步完成")
        db.commit()
        return {"rows_affected": count, "job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/securities/hk-stock")
def sync_hk_stock_securities(
    list_status: str = Query(default="L"),
    limit: int | None = Query(default=None, ge=1, le=5000),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    repo = SnapshotRepository(db)
    job = repo.create_job_log(
        "sync_hk_stock_security_master",
        payload={"list_status": list_status, "limit": limit},
    )
    try:
        count = MarketDataService.from_settings(db).sync_hk_stock_security_master(
            list_status=list_status,
            limit=limit,
        )
        repo.finish_job_log(job, "success", rows_affected=count, message="港股基础信息同步完成")
        db.commit()
        return {"rows_affected": count, "job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/securities/us-stock")
def sync_us_stock_securities(
    list_status: str = Query(default="L"),
    limit: int | None = Query(default=None, ge=1, le=5000),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    repo = SnapshotRepository(db)
    job = repo.create_job_log(
        "sync_us_stock_security_master",
        payload={"list_status": list_status, "limit": limit},
    )
    try:
        count = MarketDataService.from_settings(db).sync_us_stock_security_master(
            list_status=list_status,
            limit=limit,
        )
        repo.finish_job_log(job, "success", rows_affected=count, message="美股基础信息同步完成")
        db.commit()
        return {"rows_affected": count, "job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/securities/cn-public-fund")
def sync_cn_public_funds(
    market: str = Query(default="E"),
    status: str = Query(default="L"),
    limit: int | None = Query(default=None, ge=1, le=5000),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    repo = SnapshotRepository(db)
    job = repo.create_job_log(
        "sync_cn_public_fund_master",
        payload={"market": market, "status": status, "limit": limit},
    )
    try:
        count = MarketDataService.from_settings(db).sync_cn_public_fund_master(
            market=market,
            status=status,
            limit=limit,
        )
        repo.finish_job_log(job, "success", rows_affected=count, message="A股公募基金基础信息同步完成")
        db.commit()
        return {"rows_affected": count, "job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/securities/all-market-masters")
def sync_all_market_masters(
    stock_list_status: str = Query(default="L"),
    stock_exchange: str = Query(default=""),
    fund_market: str = Query(default="E"),
    fund_status: str = Query(default="L"),
    limit: int | None = Query(default=None, ge=1, le=5000),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    repo = SnapshotRepository(db)
    job = repo.create_job_log(
        "sync_all_market_masters",
        payload={
            "stock_list_status": stock_list_status,
            "stock_exchange": stock_exchange,
            "fund_market": fund_market,
            "fund_status": fund_status,
            "limit": limit,
        },
    )
    try:
        result = MarketDataService.from_settings(db).sync_all_market_masters(
            stock_list_status=stock_list_status,
            stock_exchange=stock_exchange,
            fund_market=fund_market,
            fund_status=fund_status,
            limit=limit,
        )
        total = sum(result.values())
        repo.finish_job_log(job, "success", rows_affected=total, message="四类基础信息同步完成")
        db.commit()
        return {"rows_affected": total, "detail": result, "job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/industry-maps/hk-stock")
def sync_hk_stock_industry_map(
    index_limit: int | None = Query(default=None, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    repo = SnapshotRepository(db)
    job = repo.create_job_log("sync_hk_stock_industry_map", payload={"market": "港股", "industry_source": "ths", "index_limit": index_limit})
    try:
        result = MarketDataService.from_settings(db).sync_hk_stock_industry_map(index_limit=index_limit)
        repo.finish_job_log(job, "success", rows_affected=result["mapping_count"], message="港股行业映射同步完成")
        db.commit()
        return result | {"job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/industry-maps/us-stock")
def sync_us_stock_industry_map(
    index_limit: int | None = Query(default=None, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    repo = SnapshotRepository(db)
    job = repo.create_job_log("sync_us_stock_industry_map", payload={"market": "美股", "industry_source": "ths", "index_limit": index_limit})
    try:
        result = MarketDataService.from_settings(db).sync_us_stock_industry_map(index_limit=index_limit)
        repo.finish_job_log(job, "success", rows_affected=result["mapping_count"], message="美股行业映射同步完成")
        db.commit()
        return result | {"job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/industry-maps/hk-us")
def sync_hk_us_industry_maps(
    index_limit: int | None = Query(default=None, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    repo = SnapshotRepository(db)
    job = repo.create_job_log("sync_hk_us_industry_maps", payload={"markets": ["港股", "美股"], "industry_source": "ths", "index_limit": index_limit})
    try:
        result = MarketDataService.from_settings(db).sync_hk_us_industry_maps(index_limit=index_limit)
        total = sum(item["mapping_count"] for item in result.values())
        repo.finish_job_log(job, "success", rows_affected=total, message="港股和美股行业映射同步完成")
        db.commit()
        return {"rows_affected": total, "detail": result, "job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/trade-calendar")
def sync_trade_calendar(
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    exchange: str = Query(default="SSE"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    start_date = start_date or _today_text()
    end_date = end_date or _today_text()
    repo = SnapshotRepository(db)
    job = repo.create_job_log("sync_trade_calendar", payload={"start_date": start_date, "end_date": end_date, "exchange": exchange})
    try:
        count = MarketDataService.from_settings(db).sync_trade_calendar(start_date=start_date, end_date=end_date, exchange=exchange)
        repo.finish_job_log(job, "success", rows_affected=count, message="交易日历同步完成")
        db.commit()
        return {"rows_affected": count, "job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/daily")
def sync_daily(
    trade_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    trade_date = trade_date or _today_text()
    repo = SnapshotRepository(db)
    job = repo.create_job_log("sync_daily_prices", job_date=date.fromisoformat(trade_date), payload={"trade_date": trade_date})
    try:
        count = MarketDataService.from_settings(db).sync_daily_prices_by_trade_date(trade_date=trade_date)
        repo.finish_job_log(job, "success", rows_affected=count, message="日线行情同步完成")
        db.commit()
        return {"rows_affected": count, "job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/adj-factor")
def sync_adj_factor(
    trade_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    trade_date = trade_date or _today_text()
    repo = SnapshotRepository(db)
    job = repo.create_job_log("sync_adj_factor", job_date=date.fromisoformat(trade_date), payload={"trade_date": trade_date})
    try:
        count = MarketDataService.from_settings(db).sync_adj_factor_by_trade_date(trade_date=trade_date)
        repo.finish_job_log(job, "success", rows_affected=count, message="复权因子同步完成")
        db.commit()
        return {"rows_affected": count, "job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/build/snapshots")
def build_snapshots(
    trade_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    trade_date = trade_date or _today_text()
    repo = SnapshotRepository(db)
    job = repo.create_job_log("build_portfolio_snapshots", job_date=date.fromisoformat(trade_date), payload={"trade_date": trade_date})
    try:
        result = PortfolioSnapshotService(db).build_all_daily_snapshots(trade_date=trade_date)
        repo.finish_job_log(job, "success", rows_affected=int(result["rows_affected"]), message="组合快照构建完成")
        db.commit()
        return result | {"job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise


@router.post("/sync/post-market")
def sync_post_market(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    repo = SnapshotRepository(db)
    job = repo.create_job_log("post_market_sync", payload={"triggered_by": current_user.nickname})
    try:
        result = MarketDataService.from_settings(db).run_post_market_sync()
        total_rows = (
            result["holdings_updated"]
            + result["archive"]["portfolio_snapshots"]
            + result["archive"]["holding_snapshots"]
            + result["snapshots"]["portfolio_snapshots"]
            + result["snapshots"]["holding_snapshots"]
        )
        repo.finish_job_log(job, result["status"], rows_affected=total_rows, message="盘后同步完成")
        db.commit()
        return result | {"job_id": job.id}
    except Exception as exc:
        repo.finish_job_log(job, "failed", message=str(exc))
        db.commit()
        raise
