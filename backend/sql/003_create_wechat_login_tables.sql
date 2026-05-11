USE `proana`;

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
