-- Add trade_date column to holdings table for daily sync job
ALTER TABLE `holdings`
  ADD COLUMN `trade_date` DATE NULL AFTER `manual_prev_close`,
  ADD KEY `idx_holdings_trade_date` (`trade_date`);
