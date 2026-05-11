CREATE DATABASE IF NOT EXISTS `proana`
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE `proana`;

CREATE TABLE IF NOT EXISTS `securities` (
  `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
  `ts_code` VARCHAR(20) NOT NULL,
  `symbol` VARCHAR(20) NOT NULL,
  `sec_name` VARCHAR(100) NOT NULL,
  `fullname` VARCHAR(255) DEFAULT NULL,
  `enname` VARCHAR(255) DEFAULT NULL,
  `cnspell` VARCHAR(100) DEFAULT NULL,
  `market` VARCHAR(50) DEFAULT NULL,
  `exchange` VARCHAR(20) DEFAULT NULL,
  `area` VARCHAR(100) DEFAULT NULL,
  `industry` VARCHAR(100) DEFAULT NULL,
  `curr_type` VARCHAR(20) DEFAULT NULL,
  `list_status` CHAR(1) NOT NULL DEFAULT 'L',
  `list_date` DATE DEFAULT NULL,
  `delist_date` DATE DEFAULT NULL,
  `is_hs` CHAR(1) DEFAULT NULL,
  `act_name` VARCHAR(255) DEFAULT NULL,
  `act_ent_type` VARCHAR(100) DEFAULT NULL,
  `asset_type` VARCHAR(20) NOT NULL DEFAULT 'stock',
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `source` VARCHAR(30) NOT NULL DEFAULT 'tushare',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uniq_ts_code` (`ts_code`),
  KEY `idx_symbol_exchange` (`symbol`, `exchange`),
  KEY `idx_list_status` (`list_status`),
  KEY `idx_market` (`market`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `security_master_a_share` (
  `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
  `ts_code` VARCHAR(20) NOT NULL,
  `symbol` VARCHAR(20) NOT NULL,
  `sec_name` VARCHAR(100) NOT NULL,
  `fullname` VARCHAR(255) DEFAULT NULL,
  `enname` VARCHAR(255) DEFAULT NULL,
  `cnspell` VARCHAR(100) DEFAULT NULL,
  `market` VARCHAR(50) DEFAULT NULL,
  `exchange` VARCHAR(20) DEFAULT NULL,
  `area` VARCHAR(100) DEFAULT NULL,
  `industry` VARCHAR(100) DEFAULT NULL,
  `curr_type` VARCHAR(20) DEFAULT NULL,
  `list_status` CHAR(1) NOT NULL DEFAULT 'L',
  `list_date` DATE DEFAULT NULL,
  `delist_date` DATE DEFAULT NULL,
  `is_hs` CHAR(1) DEFAULT NULL,
  `act_name` VARCHAR(255) DEFAULT NULL,
  `act_ent_type` VARCHAR(100) DEFAULT NULL,
  `source` VARCHAR(30) NOT NULL DEFAULT 'tushare',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uniq_a_share_ts_code` (`ts_code`),
  KEY `idx_a_share_symbol` (`symbol`),
  KEY `idx_a_share_exchange` (`exchange`),
  KEY `idx_a_share_market` (`market`),
  KEY `idx_a_share_list_status` (`list_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `security_master_hk_stock` (
  `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
  `ts_code` VARCHAR(20) NOT NULL,
  `symbol` VARCHAR(20) NOT NULL,
  `sec_name` VARCHAR(100) NOT NULL,
  `fullname` VARCHAR(255) DEFAULT NULL,
  `enname` VARCHAR(255) DEFAULT NULL,
  `cnspell` VARCHAR(100) DEFAULT NULL,
  `market` VARCHAR(50) DEFAULT NULL,
  `exchange` VARCHAR(20) DEFAULT NULL,
  `area` VARCHAR(100) DEFAULT NULL,
  `industry` VARCHAR(100) DEFAULT NULL,
  `curr_type` VARCHAR(20) DEFAULT NULL,
  `list_status` CHAR(1) NOT NULL DEFAULT 'L',
  `list_date` DATE DEFAULT NULL,
  `delist_date` DATE DEFAULT NULL,
  `source` VARCHAR(30) NOT NULL DEFAULT 'tushare',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uniq_hk_stock_ts_code` (`ts_code`),
  KEY `idx_hk_stock_symbol` (`symbol`),
  KEY `idx_hk_stock_exchange` (`exchange`),
  KEY `idx_hk_stock_market` (`market`),
  KEY `idx_hk_stock_list_status` (`list_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `security_master_us_stock` (
  `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
  `ts_code` VARCHAR(20) NOT NULL,
  `symbol` VARCHAR(20) NOT NULL,
  `sec_name` VARCHAR(100) NOT NULL,
  `fullname` VARCHAR(255) DEFAULT NULL,
  `enname` VARCHAR(255) DEFAULT NULL,
  `cnspell` VARCHAR(100) DEFAULT NULL,
  `market` VARCHAR(50) DEFAULT NULL,
  `exchange` VARCHAR(20) DEFAULT NULL,
  `area` VARCHAR(100) DEFAULT NULL,
  `industry` VARCHAR(100) DEFAULT NULL,
  `curr_type` VARCHAR(20) DEFAULT NULL,
  `list_status` CHAR(1) NOT NULL DEFAULT 'L',
  `list_date` DATE DEFAULT NULL,
  `delist_date` DATE DEFAULT NULL,
  `source` VARCHAR(30) NOT NULL DEFAULT 'tushare',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uniq_us_stock_ts_code` (`ts_code`),
  KEY `idx_us_stock_symbol` (`symbol`),
  KEY `idx_us_stock_exchange` (`exchange`),
  KEY `idx_us_stock_market` (`market`),
  KEY `idx_us_stock_list_status` (`list_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `security_master_cn_public_fund` (
  `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
  `ts_code` VARCHAR(20) NOT NULL,
  `symbol` VARCHAR(20) NOT NULL,
  `fund_name` VARCHAR(120) NOT NULL,
  `management` VARCHAR(120) DEFAULT NULL,
  `custodian` VARCHAR(120) DEFAULT NULL,
  `fund_type` VARCHAR(80) DEFAULT NULL,
  `invest_type` VARCHAR(80) DEFAULT NULL,
  `benchmark` VARCHAR(255) DEFAULT NULL,
  `status` VARCHAR(30) DEFAULT NULL,
  `market` VARCHAR(50) DEFAULT NULL,
  `exchange` VARCHAR(20) DEFAULT NULL,
  `list_date` DATE DEFAULT NULL,
  `issue_date` DATE DEFAULT NULL,
  `due_date` DATE DEFAULT NULL,
  `delist_date` DATE DEFAULT NULL,
  `source` VARCHAR(30) NOT NULL DEFAULT 'tushare',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uniq_cn_public_fund_ts_code` (`ts_code`),
  KEY `idx_cn_public_fund_symbol` (`symbol`),
  KEY `idx_cn_public_fund_exchange` (`exchange`),
  KEY `idx_cn_public_fund_type` (`fund_type`),
  KEY `idx_cn_public_fund_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `security_industry_map` (
  `market` VARCHAR(20) NOT NULL,
  `code` VARCHAR(30) NOT NULL,
  `industry_source` VARCHAR(30) NOT NULL,
  `industry_code` VARCHAR(30) NOT NULL,
  `industry_name` VARCHAR(120) NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`market`, `code`, `industry_source`, `industry_code`),
  KEY `idx_security_industry_map_market_code` (`market`, `code`),
  KEY `idx_security_industry_map_industry` (`industry_source`, `industry_code`, `industry_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `trade_calendar` (
  `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
  `market` VARCHAR(16) NOT NULL DEFAULT '',
  `exchange` VARCHAR(20) NOT NULL,
  `cal_date` DATE NOT NULL,
  `is_open` TINYINT(1) NOT NULL,
  `pretrade_date` DATE DEFAULT NULL,
  `nexttrade_date` DATE DEFAULT NULL,
  `source` VARCHAR(32) NOT NULL DEFAULT 'tushare',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uniq_exchange_date` (`exchange`, `cal_date`),
  KEY `idx_market_date` (`market`, `cal_date`),
  KEY `idx_is_open` (`exchange`, `is_open`, `cal_date`),
  KEY `idx_market_isopen_date` (`market`, `is_open`, `cal_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `security_price_daily` (
  `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
  `security_id` BIGINT DEFAULT NULL,
  `ts_code` VARCHAR(20) NOT NULL,
  `trade_date` DATE NOT NULL,
  `open_price` DECIMAL(18,4) DEFAULT NULL,
  `high_price` DECIMAL(18,4) DEFAULT NULL,
  `low_price` DECIMAL(18,4) DEFAULT NULL,
  `close_price` DECIMAL(18,4) DEFAULT NULL,
  `pre_close_price` DECIMAL(18,4) DEFAULT NULL,
  `change_amount` DECIMAL(18,4) DEFAULT NULL,
  `pct_chg` DECIMAL(10,4) DEFAULT NULL,
  `vol` BIGINT DEFAULT NULL,
  `amount` DECIMAL(20,4) DEFAULT NULL,
  `adj_factor` DECIMAL(20,8) DEFAULT NULL,
  `source` VARCHAR(30) NOT NULL DEFAULT 'tushare',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uniq_ts_trade_date` (`ts_code`, `trade_date`),
  KEY `idx_security_trade_date` (`security_id`, `trade_date`),
  KEY `idx_trade_date` (`trade_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `sync_job_logs` (
  `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
  `job_name` VARCHAR(100) NOT NULL,
  `job_date` DATE DEFAULT NULL,
  `status` VARCHAR(20) NOT NULL,
  `rows_affected` INT NOT NULL DEFAULT 0,
  `message` TEXT DEFAULT NULL,
  `payload` JSON DEFAULT NULL,
  `started_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `finished_at` DATETIME DEFAULT NULL,
  `details` TEXT DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY `idx_job_name_date` (`job_name`, `job_date`),
  KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `users` (
  `id` CHAR(32) NOT NULL,
  `mobile` VARCHAR(20) NOT NULL,
  `nickname` VARCHAR(50) NOT NULL,
  `password_hash` VARCHAR(255) NOT NULL,
  `timezone` VARCHAR(50) NOT NULL DEFAULT 'Asia/Shanghai',
  `status` VARCHAR(20) NOT NULL DEFAULT 'active',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `last_login_at` DATETIME NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_mobile` (`mobile`),
  KEY `idx_users_mobile` (`mobile`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `auth_sessions` (
  `id` CHAR(32) NOT NULL,
  `user_id` CHAR(32) NOT NULL,
  `token_hash` VARCHAR(64) NOT NULL,
  `expires_at` DATETIME NOT NULL,
  `user_agent` VARCHAR(255) NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `last_used_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_auth_sessions_token_hash` (`token_hash`),
  KEY `idx_auth_sessions_user_id` (`user_id`),
  KEY `idx_auth_sessions_expires_at` (`expires_at`),
  CONSTRAINT `fk_auth_sessions_user_id`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `wechat_identities` (
  `id` CHAR(32) NOT NULL,
  `user_id` CHAR(32) NOT NULL,
  `appid` VARCHAR(64) NOT NULL,
  `openid` VARCHAR(80) NOT NULL,
  `unionid` VARCHAR(80) NULL,
  `session_key_hash` VARCHAR(64) NULL,
  `nickname` VARCHAR(80) NULL,
  `avatar_url` VARCHAR(500) NULL,
  `raw_profile` JSON NULL,
  `bind_status` VARCHAR(20) NOT NULL DEFAULT 'active',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `last_login_at` DATETIME NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_wechat_identities_appid_openid` (`appid`, `openid`),
  KEY `idx_wechat_identities_user_id` (`user_id`),
  KEY `idx_wechat_identities_appid` (`appid`),
  KEY `idx_wechat_identities_openid` (`openid`),
  KEY `idx_wechat_identities_unionid` (`unionid`),
  CONSTRAINT `fk_wechat_identities_user_id`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `user_preferences` (
  `user_id` CHAR(32) NOT NULL,
  `report_style` VARCHAR(120) NOT NULL DEFAULT '专业、克制、结论优先',
  `report_schedule` VARCHAR(120) NOT NULL DEFAULT '收盘后生成每日主报告',
  `report_focus` JSON NOT NULL,
  `notification_inbox_enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `notification_risk_level` VARCHAR(50) NOT NULL DEFAULT '仅高优先级',
  `notification_digest_enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `default_benchmarks` VARCHAR(80) NOT NULL DEFAULT 'QQQ / SPY',
  `default_risk_profile` VARCHAR(50) NOT NULL DEFAULT '成长型',
  `default_language` VARCHAR(30) NOT NULL DEFAULT '中文',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`),
  CONSTRAINT `fk_user_preferences_user_id`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `portfolios` (
  `id` CHAR(32) NOT NULL,
  `user_id` CHAR(32) NOT NULL,
  `name` VARCHAR(100) NOT NULL,
  `tag` VARCHAR(100) NULL,
  `benchmark` VARCHAR(50) NULL,
  `risk_preference` VARCHAR(30) NULL,
  `financing_liability` DOUBLE NOT NULL DEFAULT 0,
  `description` TEXT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_portfolios_user_id` (`user_id`),
  CONSTRAINT `fk_portfolios_user_id`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `portfolio_profiles` (
  `portfolio_id` CHAR(32) NOT NULL,
  `portfolio_type` VARCHAR(50) NULL,
  `target_market` VARCHAR(50) NULL,
  `investment_style` VARCHAR(160) NULL,
  `focus_tags` JSON NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`portfolio_id`),
  CONSTRAINT `fk_portfolio_profiles_portfolio_id`
    FOREIGN KEY (`portfolio_id`) REFERENCES `portfolios` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `holdings` (
  `id` CHAR(32) NOT NULL,
  `portfolio_id` CHAR(32) NOT NULL,
  `symbol` VARCHAR(30) NOT NULL,
  `name` VARCHAR(100) NOT NULL,
  `market` VARCHAR(20) NOT NULL,
  `quantity` DOUBLE NOT NULL,
  `cost_price` DOUBLE NOT NULL,
  `buy_date` DATE NULL,
  `tag` VARCHAR(50) NULL,
  `note` TEXT NULL,
  `industry` VARCHAR(50) NULL,
  `volatility_level` VARCHAR(20) NULL,
  `is_core` TINYINT(1) NOT NULL DEFAULT 0,
  `manual_latest_price` DOUBLE NULL,
  `manual_prev_close` DOUBLE NULL,
  `trade_date` DATE NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_holdings_portfolio_id` (`portfolio_id`),
  KEY `idx_holdings_symbol` (`symbol`),
  CONSTRAINT `fk_holdings_portfolio_id`
    FOREIGN KEY (`portfolio_id`) REFERENCES `portfolios` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `price_snapshots` (
  `id` CHAR(32) NOT NULL,
  `symbol` VARCHAR(30) NOT NULL,
  `market` VARCHAR(20) NOT NULL,
  `trade_date` DATE NOT NULL,
  `open_price` DOUBLE NULL,
  `close_price` DOUBLE NOT NULL,
  `high_price` DOUBLE NULL,
  `low_price` DOUBLE NULL,
  `prev_close` DOUBLE NULL,
  `change_percent` DOUBLE NULL,
  `volume` BIGINT NULL,
  `quote_source` VARCHAR(30) NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_price_snapshot_symbol_day` (`symbol`, `market`, `trade_date`),
  KEY `idx_price_snapshots_symbol` (`symbol`),
  KEY `idx_price_snapshots_market` (`market`),
  KEY `idx_price_snapshots_trade_date` (`trade_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `ai_reports` (
  `id` CHAR(32) NOT NULL,
  `portfolio_id` CHAR(32) NOT NULL,
  `report_date` DATE NOT NULL,
  `version` INT NOT NULL DEFAULT 1,
  `headline` VARCHAR(160) NOT NULL,
  `summary` VARCHAR(255) NOT NULL,
  `conclusion` TEXT NOT NULL,
  `attribution` JSON NOT NULL,
  `structure_check` JSON NOT NULL,
  `risk_alerts` JSON NOT NULL,
  `tomorrow_focus` JSON NOT NULL,
  `one_line_suggestion` VARCHAR(200) NOT NULL,
  `data_notes` JSON NOT NULL,
  `metrics` JSON NOT NULL,
  `generation_mode` VARCHAR(30) NOT NULL DEFAULT 'template',
  `model_name` VARCHAR(100) NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_ai_reports_portfolio_date` (`portfolio_id`, `report_date`),
  KEY `idx_ai_reports_report_date` (`report_date`),
  CONSTRAINT `fk_ai_reports_portfolio_id`
    FOREIGN KEY (`portfolio_id`) REFERENCES `portfolios` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `portfolio_daily_snapshots` (
  `id` CHAR(32) NOT NULL,
  `portfolio_id` CHAR(32) NOT NULL,
  `snapshot_date` DATE NOT NULL,
  `total_market_value` DOUBLE NOT NULL,
  `total_cost` DOUBLE NOT NULL,
  `daily_pnl` DOUBLE NOT NULL,
  `total_pnl` DOUBLE NOT NULL,
  `total_return` DOUBLE NOT NULL,
  `risk_score` INT NOT NULL,
  `concentration_top1` DOUBLE NOT NULL,
  `concentration_top3` DOUBLE NOT NULL,
  `summary` VARCHAR(255) NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_portfolio_daily_snapshots_portfolio_date` (`portfolio_id`, `snapshot_date`),
  KEY `idx_portfolio_daily_snapshots_snapshot_date` (`snapshot_date`),
  CONSTRAINT `fk_portfolio_daily_snapshots_portfolio_id`
    FOREIGN KEY (`portfolio_id`) REFERENCES `portfolios` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `holding_daily_snapshots` (
  `id` CHAR(32) NOT NULL,
  `portfolio_id` CHAR(32) NOT NULL,
  `holding_id` CHAR(32) NOT NULL,
  `symbol` VARCHAR(30) NOT NULL,
  `trade_date` DATE NOT NULL,
  `quantity` DOUBLE NOT NULL,
  `cost_price` DOUBLE NOT NULL,
  `close_price` DOUBLE NOT NULL,
  `market_value` DOUBLE NOT NULL,
  `position_ratio` DOUBLE NOT NULL,
  `daily_pnl` DOUBLE NOT NULL,
  `total_pnl` DOUBLE NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_holding_snapshot_day` (`holding_id`, `trade_date`),
  KEY `idx_holding_daily_snapshots_portfolio_id` (`portfolio_id`),
  KEY `idx_holding_daily_snapshots_holding_id` (`holding_id`),
  KEY `idx_holding_daily_snapshots_symbol` (`symbol`),
  KEY `idx_holding_daily_snapshots_trade_date` (`trade_date`),
  CONSTRAINT `fk_holding_daily_snapshots_portfolio_id`
    FOREIGN KEY (`portfolio_id`) REFERENCES `portfolios` (`id`)
    ON DELETE CASCADE,
  CONSTRAINT `fk_holding_daily_snapshots_holding_id`
    FOREIGN KEY (`holding_id`) REFERENCES `holdings` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `risk_events` (
  `id` CHAR(32) NOT NULL,
  `portfolio_id` CHAR(32) NOT NULL,
  `holding_id` CHAR(32) NULL,
  `symbol` VARCHAR(30) NULL,
  `event_type` VARCHAR(50) NOT NULL,
  `event_level` VARCHAR(20) NOT NULL,
  `title` VARCHAR(255) NOT NULL,
  `content` TEXT NOT NULL,
  `event_date` DATETIME NOT NULL,
  `status` VARCHAR(20) NOT NULL DEFAULT 'active',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_risk_events_portfolio_id` (`portfolio_id`),
  KEY `idx_risk_events_holding_id` (`holding_id`),
  KEY `idx_risk_events_symbol` (`symbol`),
  KEY `idx_risk_events_event_date` (`event_date`),
  CONSTRAINT `fk_risk_events_portfolio_id`
    FOREIGN KEY (`portfolio_id`) REFERENCES `portfolios` (`id`)
    ON DELETE CASCADE,
  CONSTRAINT `fk_risk_events_holding_id`
    FOREIGN KEY (`holding_id`) REFERENCES `holdings` (`id`)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `notifications` (
  `id` CHAR(32) NOT NULL,
  `portfolio_id` CHAR(32) NULL,
  `category` VARCHAR(30) NOT NULL,
  `title` VARCHAR(120) NOT NULL,
  `body` VARCHAR(255) NOT NULL,
  `is_read` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_notifications_portfolio_id` (`portfolio_id`),
  KEY `idx_notifications_created_at` (`created_at`),
  CONSTRAINT `fk_notifications_portfolio_id`
    FOREIGN KEY (`portfolio_id`) REFERENCES `portfolios` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 基准指数表
-- ============================================================
CREATE TABLE IF NOT EXISTS `benchmark_info` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `name` VARCHAR(50) NOT NULL,
  `symbol` VARCHAR(30) NOT NULL,
  `market` VARCHAR(20) NOT NULL,
  `yahoo_symbol` VARCHAR(30) DEFAULT NULL,
  `tushare_symbol` VARCHAR(30) DEFAULT NULL,
  `akshare_symbol` VARCHAR(30) DEFAULT NULL,
  `category` VARCHAR(30) DEFAULT NULL,
  `description` VARCHAR(255) DEFAULT NULL,
  `is_active` TINYINT(1) DEFAULT 1,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uniq_symbol` (`symbol`),
  KEY `idx_name` (`name`),
  KEY `idx_market` (`market`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `benchmark_quotes` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `benchmark_id` BIGINT NOT NULL,
  `trade_date` DATE NOT NULL,
  `open_price` DECIMAL(18,4) DEFAULT NULL,
  `high_price` DECIMAL(18,4) DEFAULT NULL,
  `low_price` DECIMAL(18,4) DEFAULT NULL,
  `close_price` DECIMAL(18,4) DEFAULT NULL,
  `pre_close_price` DECIMAL(18,4) DEFAULT NULL,
  `change_amount` DECIMAL(18,4) DEFAULT NULL,
  `pct_chg` DECIMAL(10,4) DEFAULT NULL,
  `volume` BIGINT DEFAULT NULL,
  `amount` DECIMAL(20,4) DEFAULT NULL,
  `source` VARCHAR(30) DEFAULT 'yfinance',
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uniq_benchmark_date` (`benchmark_id`, `trade_date`),
  KEY `idx_benchmark_id` (`benchmark_id`),
  KEY `idx_trade_date` (`trade_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 加密货币表
-- ============================================================
CREATE TABLE IF NOT EXISTS `crypto_assets` (
  `id` CHAR(32) NOT NULL,
  `coingecko_id` VARCHAR(100) NOT NULL,
  `symbol` VARCHAR(50) NOT NULL,
  `name` VARCHAR(100) NOT NULL,
  `image_url` VARCHAR(255) DEFAULT NULL,
  `market_cap_rank` INT DEFAULT NULL,
  `platforms_json` TEXT DEFAULT NULL,
  `is_active` TINYINT(1) DEFAULT 1,
  `source` VARCHAR(30) DEFAULT 'coingecko',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_coingecko_id` (`coingecko_id`),
  KEY `idx_symbol` (`symbol`),
  KEY `idx_name` (`name`),
  KEY `idx_market_cap_rank` (`market_cap_rank`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `crypto_latest_quotes` (
  `id` CHAR(32) NOT NULL,
  `coingecko_id` VARCHAR(100) NOT NULL,
  `price_usd` DECIMAL(24,8) DEFAULT NULL,
  `market_cap_usd` DECIMAL(24,2) DEFAULT NULL,
  `volume_24h_usd` DECIMAL(24,2) DEFAULT NULL,
  `change_24h_pct` DECIMAL(10,4) DEFAULT NULL,
  `last_updated_at` DATETIME DEFAULT NULL,
  `source` VARCHAR(30) DEFAULT 'coingecko',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_quote_coingecko_id` (`coingecko_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `user_crypto_holdings` (
  `id` CHAR(32) NOT NULL,
  `user_id` CHAR(32) NOT NULL,
  `coingecko_id` VARCHAR(50) NOT NULL,
  `symbol` VARCHAR(20) NOT NULL,
  `name` VARCHAR(100) NOT NULL,
  `amount` DECIMAL(24,8) NOT NULL,
  `avg_cost_usd` DECIMAL(18,4) NOT NULL,
  `remark` TEXT DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_coingecko_id` (`coingecko_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `user_preferences` (
  `user_id`,
  `report_style`,
  `report_schedule`,
  `report_focus`,
  `notification_inbox_enabled`,
  `notification_risk_level`,
  `notification_digest_enabled`,
  `default_benchmarks`,
  `default_risk_profile`,
  `default_language`
)
SELECT
  `id`,
  '专业、克制、结论优先',
  '收盘后生成每日主报告',
  JSON_ARRAY('集中度', '回撤', '财报', '宏观数据'),
  1,
  '仅高优先级',
  1,
  'QQQ / SPY',
  '成长型',
  '中文'
FROM `users`
WHERE NOT EXISTS (
  SELECT 1 FROM `user_preferences` WHERE `user_preferences`.`user_id` = `users`.`id`
);
