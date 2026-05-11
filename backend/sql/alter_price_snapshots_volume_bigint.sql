-- 2026-04-21: price_snapshots.volume 从 INT 改为 BIGINT
-- 原因：A股指数（如沪深300）成交量超过 21 亿，超出 MySQL INT 范围

ALTER TABLE price_snapshots MODIFY COLUMN volume BIGINT;
