from __future__ import annotations

import logging
from datetime import date
from typing import Any

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from ..database import SessionLocal
from ..models import Holding, ScheduledJob
from ..repositories.snapshot_repo import SnapshotRepository
from .market_data_service import MarketDataService

logger = logging.getLogger(__name__)

_JOB_TYPE_META: dict[str, dict[str, str]] = {
    "sync_hk_holdings_prices": {
        "label": "同步港股持仓行情",
        "function_name": "MarketDataService.backfill_holding_price",
        "description": "遍历港股持仓并回填最新价格和交易日。",
    },
    "sync_us_holdings_prices": {
        "label": "同步美股持仓行情",
        "function_name": "MarketDataService.backfill_holding_price",
        "description": "遍历美股持仓并补齐价格、交易日期等行情字段。",
    },
    "sync_a_holdings_prices": {
        "label": "同步A股持仓行情",
        "function_name": "MarketDataService.backfill_holding_price",
        "description": "对 A 股和基金持仓执行价格回填。",
    },
    "sync_trade_calendar": {
        "label": "交易日历同步",
        "function_name": "MarketDataService.sync_trade_calendar",
        "description": "同步交易所日历，更新当日开闭市基础数据。",
    },
    "security_master_a_share": {
        "label": "A股证券主数据同步",
        "function_name": "MarketDataService.sync_a_share_security_master",
        "description": "从 Tushare 同步 A 股基础信息（股票代码、名称、交易所等）。",
    },
    "security_master_hk_stock": {
        "label": "港股证券主数据同步",
        "function_name": "MarketDataService.sync_hk_stock_security_master",
        "description": "从 Tushare 同步港股基础信息。",
    },
    "security_master_us_stock": {
        "label": "美股证券主数据同步",
        "function_name": "MarketDataService.sync_us_stock_security_master",
        "description": "从 Tushare 同步美股基础信息。",
    },
    "security_master_cn_public_fund": {
        "label": "公募基金主数据同步",
        "function_name": "MarketDataService.sync_cn_public_fund_master",
        "description": "从 Tushare 同步中国公募基金基础信息。",
    },
    "security_industry_map": {
        "label": "港股/美股行业映射同步",
        "function_name": "MarketDataService.sync_hk_us_industry_maps",
        "description": "从 Tushare 同步港股和美股的行业分类映射。",
    },
    "sync_crypto_coin_list": {
        "label": "加密货币币种库同步",
        "function_name": "CryptoAssetService.sync_coin_list",
        "description": "从 CoinGecko 同步所有支持的加密货币列表。",
    },
    "sync_crypto_markets": {
        "label": "加密货币市场数据同步",
        "function_name": "CryptoAssetService.sync_top_markets",
        "description": "从 CoinGecko 同步前 1000 个币种的价格、市值、成交量。",
    },
}

_JOB_PRESETS: list[dict[str, str | bool]] = [
    {
        "name": "A股收盘后行情同步",
        "job_type": "sync_a_holdings_prices",
        "cron_expression": "15 15 * * 1-5",
        "is_enabled": True,
        "description": "推荐在 A 股收盘后 15 分钟执行，刷新 A 股和基金持仓行情。",
    },
    {
        "name": "港股收盘后行情同步",
        "job_type": "sync_hk_holdings_prices",
        "cron_expression": "20 16 * * 1-5",
        "is_enabled": True,
        "description": "推荐在港股收盘后执行，补齐港股持仓价格。",
    },
    {
        "name": "美股收盘后行情同步",
        "job_type": "sync_us_holdings_prices",
        "cron_expression": "30 7 * * 2-6",
        "is_enabled": True,
        "description": "按北京时间次日早晨执行，刷新美股持仓收盘价。",
    },
    {
        "name": "交易日日历早间同步",
        "job_type": "sync_trade_calendar",
        "cron_expression": "0 9 * * 1-5",
        "is_enabled": True,
        "description": "交易日前同步日历，保证后续行情任务的日期基础数据完整。",
    },
    {
        "name": "A股证券主数据同步",
        "job_type": "security_master_a_share",
        "cron_expression": "30 9 * * 1",
        "is_enabled": True,
        "description": "每周一同步 A 股证券基础信息，更新股票代码、名称、交易所等。",
    },
    {
        "name": "港股证券主数据同步",
        "job_type": "security_master_hk_stock",
        "cron_expression": "35 9 * * 1",
        "is_enabled": True,
        "description": "每周一同步港股证券基础信息。",
    },
    {
        "name": "美股证券主数据同步",
        "job_type": "security_master_us_stock",
        "cron_expression": "40 9 * * 1",
        "is_enabled": True,
        "description": "每周一同步美股证券基础信息。",
    },
    {
        "name": "公募基金主数据同步",
        "job_type": "security_master_cn_public_fund",
        "cron_expression": "45 9 * * 1",
        "is_enabled": True,
        "description": "每周一同步中国公募基金基础信息。",
    },
    {
        "name": "港股/美股行业映射同步",
        "job_type": "security_industry_map",
        "cron_expression": "50 9 * * 1",
        "is_enabled": True,
        "description": "每周一同步港股和美股的行业分类映射。",
    },
    {
        "name": "加密货币币种库同步",
        "job_type": "sync_crypto_coin_list",
        "cron_expression": "0 2 * * *",
        "is_enabled": True,
        "description": "每天凌晨同步 CoinGecko 币种主数据。",
    },
    {
        "name": "加密货币市场数据同步",
        "job_type": "sync_crypto_markets",
        "cron_expression": "*/10 * * * *",
        "is_enabled": True,
        "description": "每 10 分钟同步前 1000 个币种的市场数据。",
    },

]

scheduler = BackgroundScheduler()


def _run_scheduled_job(job_id: str, job_type: str) -> None:
    """APScheduler 回调：在新 session 中执行具体任务。"""
    db = SessionLocal()
    try:
        service = MarketDataService.for_backfill(db)
        repo = SnapshotRepository(db)

        # 写开始日志
        log = repo.create_job_log(job_type, payload={"scheduled_job_id": job_id, "trigger": "cron"})
        db.commit()

        result: dict[str, Any] = {}
        status = "success"
        message = ""
        holding_details: list[dict] = []

        def _backfill_holdings(holdings: list[Holding]) -> int:
            updated = 0
            for holding in holdings:
                old_price = holding.manual_latest_price
                old_date = holding.trade_date
                try:
                    ok = service.backfill_holding_price(holding)
                    price_changed = holding.manual_latest_price != old_price
                    date_changed = holding.trade_date != old_date
                    is_updated = ok and (price_changed or date_changed)
                    if is_updated:
                        updated += 1
                    holding_details.append({
                        "symbol": holding.symbol,
                        "name": holding.name,
                        "market": holding.market,
                        "old_price": float(old_price) if old_price is not None else None,
                        "new_price": float(holding.manual_latest_price) if holding.manual_latest_price is not None else None,
                        "old_date": str(old_date) if old_date else None,
                        "new_date": str(holding.trade_date) if holding.trade_date else None,
                        "status": "updated" if is_updated else ("no_change" if ok else "failed"),
                        "reason": None if is_updated else ("price unchanged" if ok else "backfill failed"),
                    })
                except Exception as exc:
                    holding_details.append({
                        "symbol": holding.symbol,
                        "name": holding.name,
                        "market": holding.market,
                        "old_price": float(old_price) if old_price is not None else None,
                        "new_price": float(holding.manual_latest_price) if holding.manual_latest_price is not None else None,
                        "old_date": str(old_date) if old_date else None,
                        "new_date": str(holding.trade_date) if holding.trade_date else None,
                        "status": "failed",
                        "reason": str(exc),
                    })
            return updated

        def _build_message(job_name: str, archive, updated, bm_result, snapshot, holding_details) -> str:
            lines = [f"{job_name}"]
            lines.append(f"【归档】表=portfolio_daily_snapshots 写入 {archive.get('portfolio_snapshots', 0)} 条 / 表=holding_daily_snapshots 写入 {archive.get('holding_snapshots', 0)} 条")
            for p in archive.get("archived_portfolios", []):
                lines.append(f"  portfolio[{p['portfolio_id']}]({p['name']}): {p['snapshot_date']} → {p['table']}")
            for h in archive.get("archived_holdings", [])[:10]:
                lines.append(f"  holding[{h['holding_id']}]({h['symbol']} {h['name']}): {h['trade_date']} → {h['table']}")
            if len(archive.get("archived_holdings", [])) > 10:
                lines.append(f"  ... 共 {len(archive['archived_holdings'])} 条 holding 归档")

            lines.append(f"【行情更新】共 {updated} 条")
            updated_items = [h for h in holding_details if h.get("status") == "updated"]
            no_change_items = [h for h in holding_details if h.get("status") == "no_change"]
            failed_items = [h for h in holding_details if h.get("status") == "failed"]
            if updated_items:
                lines.append(f"  价格变化 {len(updated_items)} 条：")
                for item in updated_items:
                    lines.append(f"    {item['symbol']}({item['name']}): {item.get('old_price')}→{item.get('new_price')} | {item.get('old_date')}→{item.get('new_date')}")
            if no_change_items:
                lines.append(f"  无变化 {len(no_change_items)} 条：")
                for item in no_change_items:
                    lines.append(f"    {item['symbol']}({item['name']}): {item.get('reason', 'price unchanged')}")
            if failed_items:
                lines.append(f"  失败 {len(failed_items)} 条：")
                for item in failed_items:
                    lines.append(f"    {item['symbol']}({item['name']}): {item.get('reason', '')}")

            bm_status = bm_result.get("status", "skipped")
            lines.append(f"【基准行情】状态={bm_status}；表=benchmark_quotes/price_snapshots；共 {bm_result.get('symbols', 0)} 个基准；插入 {bm_result.get('inserted', 0)} 条 / 更新 {bm_result.get('updated', 0)} 条")
            for d in bm_result.get("benchmark_details", []):
                if d.get("error"):
                    lines.append(f"  {d['symbol']}({d['name']})[{d['market']}]: 失败={d['error']}")
                else:
                    lines.append(f"  {d['symbol']}({d['name']})[{d['market']}]: 插入={d.get('inserted', 0)} / 更新={d.get('updated', 0)} → {d.get('tables', ['benchmark_quotes'])}")
            for err in bm_result.get("errors", []):
                lines.append(f"  错误: {err}")

            lines.append(f"【快照】表=portfolio_daily_snapshots 写入 {snapshot.get('portfolio_snapshots', 0)} 条 / 表=holding_daily_snapshots 写入 {snapshot.get('holding_snapshots', 0)} 条")
            for p in snapshot.get("snapshot_portfolios", []):
                lines.append(f"  portfolio[{p['portfolio_id']}]({p['name']}): {p['snapshot_date']} mv={p['total_market_value']} → {p['table']}")
            for h in snapshot.get("snapshot_holdings", [])[:10]:
                lines.append(f"  holding[{h['holding_id']}]({h['symbol']} {h['name']}): {h['trade_date']} close={h['close_price']} → {h['table']}")
            if len(snapshot.get("snapshot_holdings", [])) > 10:
                lines.append(f"  ... 共 {len(snapshot['snapshot_holdings'])} 条 holding 快照")

            return "\n".join(lines)

        try:
            if job_type == "sync_all_holdings_prices":
                archive = service.archive_holdings_to_snapshots()
                holdings = db.query(Holding).all()
                updated = _backfill_holdings(holdings)
                db.commit()
                bm_result = service.sync_benchmark_quotes(days=30)
                snapshot = service.build_latest_snapshots()
                result = {"archive": archive, "holdings_updated": updated, "holding_details": holding_details, "benchmark": bm_result, "snapshots": snapshot}
                message = _build_message("全部持仓同步完成", archive, updated, bm_result, snapshot, holding_details)

            elif job_type == "sync_hk_holdings_prices":
                archive = service.archive_holdings_to_snapshots(markets=["港股"])
                holdings = db.query(Holding).filter(Holding.market == "港股").all()
                updated = _backfill_holdings(holdings)
                db.commit()
                bm_result = service.sync_benchmark_quotes(days=5, markets=["港股"], latest_only=True)
                snapshot = service.build_latest_snapshots(markets=["港股"])
                result = {"archive": archive, "holdings_updated": updated, "holding_details": holding_details, "benchmark": bm_result, "snapshots": snapshot}
                message = _build_message("港股持仓同步完成", archive, updated, bm_result, snapshot, holding_details)

            elif job_type == "sync_us_holdings_prices":
                archive = service.archive_holdings_to_snapshots(markets=["美股"])
                holdings = db.query(Holding).filter(Holding.market == "美股").all()
                updated = _backfill_holdings(holdings)
                db.commit()
                bm_result = service.sync_benchmark_quotes(days=5, markets=["美股"], latest_only=True)
                snapshot = service.build_latest_snapshots(markets=["美股"])
                result = {"archive": archive, "holdings_updated": updated, "holding_details": holding_details, "benchmark": bm_result, "snapshots": snapshot}
                message = _build_message("美股持仓同步完成", archive, updated, bm_result, snapshot, holding_details)

            elif job_type == "sync_a_holdings_prices":
                archive = service.archive_holdings_to_snapshots(markets=["A股", "基金"])
                holdings = db.query(Holding).filter(Holding.market.in_(["A股", "基金"])).all()
                updated = _backfill_holdings(holdings)
                db.commit()
                bm_result = service.sync_benchmark_quotes(days=5, markets=["A股"], latest_only=True)
                snapshot = service.build_latest_snapshots(markets=["A股", "基金"])
                result = {"archive": archive, "holdings_updated": updated, "holding_details": holding_details, "benchmark": bm_result, "snapshots": snapshot}
                message = _build_message("A股/基金持仓同步完成", archive, updated, bm_result, snapshot, holding_details)

            elif job_type == "sync_fund_holdings_prices":
                archive = service.archive_holdings_to_snapshots(markets=["基金"])
                holdings = db.query(Holding).filter(Holding.market == "基金").all()
                updated = _backfill_holdings(holdings)
                db.commit()
                bm_result = service.sync_benchmark_quotes(days=5, markets=["A股"], latest_only=True)
                snapshot = service.build_latest_snapshots(markets=["基金"])
                result = {"archive": archive, "holdings_updated": updated, "holding_details": holding_details, "benchmark": bm_result, "snapshots": snapshot}
                message = _build_message("基金持仓同步完成", archive, updated, bm_result, snapshot, holding_details)

            elif job_type == "post_market_sync":
                result = service.run_post_market_sync()
                message = "盘后同步完成"

            elif job_type == "sync_trade_calendar":
                today = date.today().strftime("%Y-%m-%d")
                cn_count = service.sync_trade_calendar(start_date=today, end_date=today, exchange="SSE")
                hk_count = service.sync_hk_trade_calendar(start_date=today, end_date=today)
                us_count = service.sync_us_trade_calendar(start_date=today, end_date=today)
                result = {"cn": cn_count, "hk": hk_count, "us": us_count}
                message = f"交易日历同步完成：A股 {cn_count} 条 / 港股 {hk_count} 条 / 美股 {us_count} 条"

            elif job_type == "security_master_a_share":
                count = service.sync_a_share_security_master()
                result = {"count": count}
                message = f"A股证券主数据同步完成：更新 {count} 条 → 表=a_share_securities"

            elif job_type == "security_master_hk_stock":
                count = service.sync_hk_stock_security_master()
                result = {"count": count}
                message = f"港股证券主数据同步完成：更新 {count} 条 → 表=hk_stock_securities"

            elif job_type == "security_master_us_stock":
                count = service.sync_us_stock_security_master()
                result = {"count": count}
                message = f"美股证券主数据同步完成：更新 {count} 条 → 表=us_stock_securities"

            elif job_type == "security_master_cn_public_fund":
                count = service.sync_cn_public_fund_master()
                result = {"count": count}
                message = f"公募基金主数据同步完成：更新 {count} 条 → 表=a_share_public_funds"

            elif job_type == "security_industry_map":
                hk_result = service.sync_hk_stock_industry_map()
                us_result = service.sync_us_stock_industry_map()
                result = {"hk_stock": hk_result, "us_stock": us_result}
                lines = ["港股/美股行业映射同步完成"]
                lines.append(f"【港股】表=industry_mappings")
                for ind_name, cnt in hk_result.items():
                    lines.append(f"  {ind_name}: {cnt} 条")
                lines.append(f"【美股】表=industry_mappings")
                for ind_name, cnt in us_result.items():
                    lines.append(f"  {ind_name}: {cnt} 条")
                message = "\n".join(lines)

            elif job_type == "sync_crypto_coin_list":
                import asyncio
                from .crypto_asset_service import CryptoAssetService
                crypto_service = CryptoAssetService(db)
                result = asyncio.run(crypto_service.sync_coin_list())
                message = f"加密货币币种库同步完成：更新 {result.get('upserted', 0)} 条 / 总计 {result.get('total', 0)} 条"

            elif job_type == "sync_crypto_markets":
                import asyncio
                from .crypto_asset_service import CryptoAssetService
                crypto_service = CryptoAssetService(db)
                result = asyncio.run(crypto_service.sync_top_markets(pages=4))
                # 同步完成后按市值排名去重
                dedup = crypto_service.deduplicate_by_rank()
                message = f"加密货币市场数据同步完成：更新资产 {result.get('updated_assets', 0)} 条 / 行情 {result.get('updated_quotes', 0)} 条 / 去重删除 {dedup.get('deleted', 0)} 条"

            else:
                status = "failed"
                message = f"未知任务类型: {job_type}"

        except Exception as exc:
            db.rollback()
            status = "failed"
            message = str(exc)
            logger.exception("Scheduled job failed: %s", job_type)

        # details 与 message 保持一致（包含归档/行情/基准/快照完整明细）
        details = message

        # 更新日志（把详细结果存入 payload）
        log.payload = {**(log.payload or {}), "result": result}
        rows_affected = result.get("holdings_updated", 0)
        if isinstance(rows_affected, dict):
            rows_affected = sum(v for v in rows_affected.values() if isinstance(v, int))
        repo.finish_job_log(log, status, rows_affected=rows_affected or 0, message=message, details=details)
        db.commit()

        # 更新 job 状态
        job = db.get(ScheduledJob, job_id)
        if job:
            from ..models.base import utcnow
            job.last_run_at = utcnow()
            job.last_run_status = status
            job.last_run_message = message
            db.commit()

    finally:
        db.close()


def _ap_job_id(job_id: str) -> str:
    return f"sj_{job_id}"


def add_job_to_scheduler(job: ScheduledJob) -> None:
    """将数据库中的 ScheduledJob 添加到 APScheduler。"""
    if not job.is_enabled:
        return
    ap_id = _ap_job_id(job.id)
    if scheduler.get_job(ap_id):
        scheduler.remove_job(ap_id)
    try:
        scheduler.add_job(
            func=_run_scheduled_job,
            trigger=CronTrigger.from_crontab(job.cron_expression),
            id=ap_id,
            args=[job.id, job.job_type],
            replace_existing=True,
        )
        logger.info("Scheduled job added: %s (%s)", job.name, job.cron_expression)
    except Exception as exc:
        logger.error("Failed to add scheduled job %s: %s", job.name, exc)


def remove_job_from_scheduler(job_id: str) -> None:
    ap_id = _ap_job_id(job_id)
    if scheduler.get_job(ap_id):
        scheduler.remove_job(ap_id)


def load_jobs_from_db() -> None:
    """启动时从数据库加载所有启用的任务。"""
    db = SessionLocal()
    try:
        jobs = db.query(ScheduledJob).filter(ScheduledJob.is_enabled == True).all()
        for job in jobs:
            add_job_to_scheduler(job)
        logger.info("Loaded %d scheduled jobs", len(jobs))
    finally:
        db.close()


def start_scheduler() -> None:
    if not scheduler.running:
        scheduler.start()
        load_jobs_from_db()


def shutdown_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)


def get_job_types() -> dict[str, str]:
    return {key: meta["label"] for key, meta in _JOB_TYPE_META.items()}


def get_job_type_metadata() -> list[dict[str, str]]:
    return [{"key": key, **meta} for key, meta in _JOB_TYPE_META.items()]


def get_job_presets() -> list[dict[str, str | bool]]:
    return [dict(item) for item in _JOB_PRESETS]
