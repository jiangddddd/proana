from app.database import SessionLocal
from app.models import Holding
from app.repositories.snapshot_repo import SnapshotRepository
from app.services.market_data_service import MarketDataService

print("Starting A-share sync...")
db = SessionLocal()
try:
    service = MarketDataService.for_backfill(db)
    repo = SnapshotRepository(db)

    print("Archiving...")
    archive = service.archive_holdings_to_snapshots(markets=["A股", "基金"])
    print(f"Archive done: portfolio={archive['portfolio_snapshots']} holding={archive['holding_snapshots']}")

    holdings = db.query(Holding).filter(Holding.market.in_(["A股", "基金"])).all()
    print(f"Found {len(holdings)} A-share/fund holdings")

    holding_details = []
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
            status = "updated" if is_updated else ("no_change" if ok else "failed")
            holding_details.append({
                "symbol": holding.symbol,
                "name": holding.name,
                "old_price": float(old_price) if old_price is not None else None,
                "new_price": float(holding.manual_latest_price) if holding.manual_latest_price is not None else None,
                "old_date": str(old_date) if old_date else None,
                "new_date": str(holding.trade_date) if holding.trade_date else None,
                "status": status,
            })
            print(f"  {holding.symbol}: {old_price}->{holding.manual_latest_price} | {old_date}->{holding.trade_date} ({status})")
        except Exception as e:
            holding_details.append({
                "symbol": holding.symbol,
                "name": holding.name,
                "status": "failed",
                "reason": str(e),
            })
            print(f"  {holding.symbol}: FAILED - {e}")

    db.commit()
    print(f"Backfill done: {updated} updated")

    print("Syncing benchmark...")
    bm_result = service.sync_benchmark_quotes(days=5, markets=["A股"], latest_only=True)
    print(f"Benchmark done: symbols={bm_result.get('symbols', 0)} inserted={bm_result.get('inserted', 0)} updated={bm_result.get('updated', 0)}")

    print("Building snapshots...")
    snapshot = service.build_latest_snapshots(markets=["A股", "基金"])
    print(f"Snapshot done: portfolio={snapshot['portfolio_snapshots']} holding={snapshot['holding_snapshots']}")

    log = repo.create_job_log("sync_a_holdings_prices", payload={"trigger": "manual"})
    db.commit()

    def _build_message(job_name, archive, updated, bm_result, snapshot, holding_details):
        lines = [f"{job_name}"]
        lines.append(f"【归档】表=portfolio_daily_snapshots 写入 {archive.get('portfolio_snapshots', 0)} 条 / 表=holding_daily_snapshots 写入 {archive.get('holding_snapshots', 0)} 条")
        for p in archive.get("archived_portfolios", []):
            lines.append(f"  portfolio[{p['portfolio_id']}]({p['name']}): {p['snapshot_date']} -> {p['table']}")
        for h in archive.get("archived_holdings", [])[:10]:
            lines.append(f"  holding[{h['holding_id']}]({h['symbol']} {h['name']}): {h['trade_date']} -> {h['table']}")
        if len(archive.get("archived_holdings", [])) > 10:
            lines.append(f"  ... 共 {len(archive['archived_holdings'])} 条 holding 归档")

        lines.append(f"【行情更新】共 {updated} 条")
        updated_items = [h for h in holding_details if h.get("status") == "updated"]
        no_change_items = [h for h in holding_details if h.get("status") == "no_change"]
        failed_items = [h for h in holding_details if h.get("status") == "failed"]
        if updated_items:
            lines.append(f"  价格变化 {len(updated_items)} 条：")
            for item in updated_items:
                lines.append(f"    {item['symbol']}({item['name']}): {item.get('old_price')}->{item.get('new_price')} | {item.get('old_date')}->{item.get('new_date')}")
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
                lines.append(f"  {d['symbol']}({d['name']})[{d['market']}]: 插入={d.get('inserted', 0)} / 更新={d.get('updated', 0)} -> {d.get('tables', ['benchmark_quotes'])}")
        for err in bm_result.get("errors", []):
            lines.append(f"  错误: {err}")

        lines.append(f"【快照】表=portfolio_daily_snapshots 写入 {snapshot.get('portfolio_snapshots', 0)} 条 / 表=holding_daily_snapshots 写入 {snapshot.get('holding_snapshots', 0)} 条")
        for p in snapshot.get("snapshot_portfolios", []):
            lines.append(f"  portfolio[{p['portfolio_id']}]({p['name']}): {p['snapshot_date']} mv={p['total_market_value']} -> {p['table']}")
        for h in snapshot.get("snapshot_holdings", [])[:10]:
            lines.append(f"  holding[{h['holding_id']}]({h['symbol']} {h['name']}): {h['trade_date']} close={h['close_price']} -> {h['table']}")
        if len(snapshot.get("snapshot_holdings", [])) > 10:
            lines.append(f"  ... 共 {len(snapshot['snapshot_holdings'])} 条 holding 快照")

        return "\n".join(lines)

    message = _build_message("A股/基金持仓同步完成", archive, updated, bm_result, snapshot, holding_details)
    details = message

    result = {"archive": archive, "holdings_updated": updated, "holding_details": holding_details, "benchmark": bm_result, "snapshots": snapshot}
    log.payload = {**(log.payload or {}), "result": result}
    repo.finish_job_log(log, "success", rows_affected=updated or 0, message=message, details=details)
    db.commit()

    print("\n=== A-share sync completed ===")
    print(message)
except Exception as e:
    import traceback
    traceback.print_exc()
finally:
    db.close()
