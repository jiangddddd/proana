-- 2026-04-22: sync_job_logs 添加 details 字段，用于存储格式化后的变更详情文本

ALTER TABLE sync_job_logs ADD COLUMN details TEXT;
