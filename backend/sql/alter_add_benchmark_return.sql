-- 为 portfolio_daily_snapshots 增加基准收益率字段
ALTER TABLE portfolio_daily_snapshots
ADD COLUMN benchmark_return_pct FLOAT NULL
AFTER total_return;
