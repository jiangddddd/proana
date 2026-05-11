# ProAna 微信小程序登录设计

## 前端流程

1. 小程序端点击“微信一键登录”。
2. 调用 `wx.login()` 获取一次性 `code`。
3. 小程序把 `code`、用户授权昵称和头像传给后端：

```http
POST /api/auth/wechat/login
Content-Type: application/json

{
  "code": "wx_login_code",
  "nickname": "用户昵称",
  "avatar_url": "https://..."
}
```

4. 后端返回现有 Bearer Token，小程序保存到 `wx.setStorageSync("proana_token", token)`。
5. 后续小程序请求继续使用：

```http
Authorization: Bearer <token>
```

这样小程序可以复用现有组合、持仓、日报、风险、提醒接口。

## 后端逻辑

1. 后端读取环境变量 `WECHAT_MINIPROGRAM_APPID` 和 `WECHAT_MINIPROGRAM_SECRET`。
2. 调用微信 `jscode2session`：

```text
GET https://api.weixin.qq.com/sns/jscode2session
```

3. 微信返回 `openid`、`session_key`，如果主体满足条件也可能返回 `unionid`。
4. 后端查 `wechat_identities`：
   - 命中 `appid + openid`：更新头像、昵称、`session_key_hash`，复用原用户。
   - 未命中但命中 `unionid`：复用同一个用户身份。
   - 都未命中：创建一个 ProAna 用户，并创建微信身份绑定记录。
5. 后端使用现有 `auth_sessions` 创建登录态，返回 Bearer Token。

## 表结构

新增表：`wechat_identities`

| 字段 | 说明 |
| --- | --- |
| `id` | 微信身份绑定记录 ID |
| `user_id` | 关联 `users.id` |
| `appid` | 微信小程序 AppID |
| `openid` | 用户在该小程序下的 openid |
| `unionid` | 微信开放平台 unionid，可为空 |
| `session_key_hash` | `session_key` 的哈希值，不保存明文 |
| `nickname` | 最近一次授权昵称 |
| `avatar_url` | 最近一次授权头像 |
| `raw_profile` | 最近一次授权资料快照 |
| `bind_status` | `active` / `revoked` 等绑定状态 |
| `created_at` | 创建时间 |
| `updated_at` | 更新时间 |
| `last_login_at` | 最近微信登录时间 |

关键索引：

- `UNIQUE(appid, openid)`：保证同一个微信身份只绑定一次。
- `INDEX(user_id)`：查用户绑定方式。
- `INDEX(unionid)`：后续支持公众号、开放平台、多小程序统一身份。

## 环境变量

```env
WECHAT_MINIPROGRAM_APPID=你的微信小程序AppID
WECHAT_MINIPROGRAM_SECRET=你的微信小程序AppSecret
WECHAT_API_BASE_URL=https://api.weixin.qq.com
WECHAT_API_TIMEOUT=8
```

## 后续可扩展

- 手机号绑定：通过微信手机号能力获取加密手机号后，单独更新 `users.mobile`。
- 多登录方式绑定：继续保留 `users` 作为主账号表，微信、手机号、邮箱都作为身份来源。
- 解绑逻辑：把 `wechat_identities.bind_status` 改成 `revoked`，不直接删除历史绑定记录。
