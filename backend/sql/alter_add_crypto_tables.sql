-- 2026-04-26: 新增加密货币相关表
-- 1. crypto_assets: CoinGecko 币种主数据
-- 2. crypto_latest_quotes: 实时行情缓存
-- 3. user_crypto_holdings: 用户加密货币持仓（独立模块）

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
