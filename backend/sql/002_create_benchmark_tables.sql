-- 基准指数信息表
CREATE TABLE IF NOT EXISTS benchmark_info (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    symbol VARCHAR(30) NOT NULL UNIQUE,
    market VARCHAR(20) NOT NULL,
    yahoo_symbol VARCHAR(30),
    tushare_symbol VARCHAR(30),
    akshare_symbol VARCHAR(30),
    category VARCHAR(30),
    description VARCHAR(255),
    is_active TINYINT(1) DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_name (name),
    INDEX idx_market (market)
);

-- 基准指数行情表
CREATE TABLE IF NOT EXISTS benchmark_quotes (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    benchmark_id BIGINT NOT NULL,
    trade_date DATE NOT NULL,
    open_price DECIMAL(18, 4),
    high_price DECIMAL(18, 4),
    low_price DECIMAL(18, 4),
    close_price DECIMAL(18, 4),
    pre_close_price DECIMAL(18, 4),
    change_amount DECIMAL(18, 4),
    pct_chg DECIMAL(10, 4),
    volume BIGINT,
    amount DECIMAL(20, 4),
    source VARCHAR(30) DEFAULT 'yfinance',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_benchmark_date (benchmark_id, trade_date),
    INDEX idx_benchmark_id (benchmark_id),
    INDEX idx_trade_date (trade_date)
);
