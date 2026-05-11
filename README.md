# 我的组合日报

## 产品定位

产品名暂定：

- 组合体检
- AI 账户助理
- 组合日报

一句话定义：

用户录入多个股票组合后，系统每天自动生成组合分析、收益归因、风险提示和关注事项。

这版项目的核心方向不是做一个大而全的股票助手，而是先做成：

`用户自己的组合日报 + 账户体检工具`

## MVP 目标

第一版先验证两件事：

1. 用户愿不愿意录入自己的组合
2. 用户愿不愿意每天看 AI 生成的组合日报

因此第一版只追求：

- 能用
- 顺手
- 有一点惊喜

暂时不做：

- 自动下单
- 券商直连
- 复杂交易系统

## 当前实现状态

当前仓库已经完成一版可运行的 `FastAPI + Vue 3 + MySQL/SQLite` MVP。

已落地的 P0 能力：

- 多组合管理：创建、查看、删除组合
- 手动持仓录入：新增、编辑、删除持仓
- 首页总览：总资产、今日总盈亏、累计总收益、风险概览
- 组合详情：持仓表、行业分布、收益归因、回撤曲线、AI 分析区
- AI 日报：生成日报、查看日报、查看历史日报
- 风险中心：集中度、主题暴露、回撤、事件敏感度模块
- 提醒中心：站内提醒、全部已读
- 设置页：日报偏好、提醒偏好、组合默认项
- 登录鉴权：手机号 + 密码 + Bearer Token
- MySQL 支持：建库建表 SQL、环境变量切换、SQLite -> MySQL 迁移脚本
- 日报副产物落库：价格快照、持仓快照、风险事件

当前日报生成策略：

- 默认先走规则层分析
- 配置了 LLM 后可生成自然语言日报
- LLM 不可用时自动回退到规则模板

## 页面结构

当前前端页面已经按你的原型方向组织：

1. 首页 / 组合列表页
   - 账户总览
   - 组合卡片列表
   - 今日 AI 一句话
   - 最新提醒
2. 组合详情页
   - 顶部概览卡
   - 持仓列表
   - 行业分布
   - 收益归因
   - 回撤曲线
   - AI 分析区
3. 新增 / 编辑持仓页
   - 股票代码、名称、市场、股数、成本价、建仓日期、标签、备注
4. AI 日报详情页
   - 今日结论
   - 收益归因
   - 结构体检
   - 风险提醒
   - 明日关注
   - 一句话建议
5. 历史分析页
   - 风险评分趋势
   - 日报时间线
   - 账户历史快照
6. 风险中心
   - 集中度风险
   - 主题暴露风险
   - 回撤承受力
   - 事件敏感度
7. 提醒中心
   - 日报提醒
   - 风险提醒
   - 事件提醒
8. 设置页
   - 日报偏好
   - 通知偏好
   - 组合默认项

## 技术栈

- 前端：`Vue 3 + Vue Router + Vite`
- 后端：`FastAPI + SQLAlchemy`
- 数据库：`MySQL` 优先，`SQLite` 作为本地兜底
- 行情：当前支持 provider 抽象，默认 Yahoo 风格实时抓取
- AI：OpenAI 兼容接口，失败回退规则模板

目录结构：

```text
backend/
  app/
    core/           配置、数据库、枚举
    integrations/   Tushare 等外部数据源客户端
    repositories/   本地库读写
    services/       行情同步、快照生成、日报生成
    jobs/           定时任务入口
    models/         用户/组合/市场/快照模型
    routers/        用户 API + 管理 API
frontend/  Vue 3 + Vite
```

## 当前数据模型

当前代码已经接入的主要表：

- `users`
- `auth_sessions`
- `user_preferences`
- `portfolios`
- `portfolio_profiles`
- `holdings`
- `price_snapshots`
- `ai_reports`
- `portfolio_daily_snapshots`
- `holding_daily_snapshots`
- `risk_events`
- `notifications`
- `securities`
- `trade_calendar`
- `security_price_daily`
- `sync_job_logs`

说明：

- 这套表结构是当前业务链路真实在用的
- `price_snapshots`、`holding_daily_snapshots`、`risk_events` 已经接入日报生成链路
- 每次生成日报时，会同步写入组合快照、持仓快照和风险事件
- Tushare 数据层已按“采集层 -> 本地标准化存储 -> 业务服务层”方式拆分

## MySQL 使用方式

### 1. 初始化数据库

项目已经提供可直接执行的 MySQL 初始化 SQL：

- [backend/sql/mysql_schema.sql](/D:/javaproject/proana/backend/sql/mysql_schema.sql)

执行方式：

```bash
mysql -u root -p < backend/sql/mysql_schema.sql
```

这份 SQL 会：

- 创建 `proana` 数据库
- 创建当前代码已经接入的所有核心表
- 为已有用户补默认 `user_preferences`

### 2. 配置环境变量

先复制环境变量模板：

```bash
cd backend
copy .env.example .env
```

`.env.example` 位置：

- [backend/.env.example](/D:/javaproject/proana/backend/.env.example)

关键数据库配置：

```env
DATABASE_BACKEND=mysql
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_DATABASE=proana
MYSQL_USER=root
MYSQL_PASSWORD=root
MYSQL_CHARSET=utf8mb4
MYSQL_AUTO_CREATE_DB=true
```

也可以直接写完整连接串：

```env
DATABASE_URL=mysql+pymysql://root:root@127.0.0.1:3306/proana?charset=utf8mb4
```

如果同时配置了 `DATABASE_URL`，它优先级更高。

关键事件源配置：

```env
EVENT_DATA_ENABLED=true
EVENT_DATA_PROVIDER=fmp
EVENT_DATA_BASE_URL=https://financialmodelingprep.com/stable
EVENT_DATA_API_KEY=your_fmp_api_key
EVENT_DATA_TIMEOUT=8
EVENT_DATA_LOOKAHEAD_DAYS=7
```

说明：

- `risk_events` 现在支持接入真实财报日历和宏观事件源
- 当前默认实现使用 `Financial Modeling Prep` 事件日历接口
- 未配置 `EVENT_DATA_API_KEY` 时，系统会保留规则风险事件，但跳过真实事件抓取

关键 Tushare 配置：

```env
TUSHARE_ENABLED=false
TUSHARE_TOKEN=your_tushare_token
TUSHARE_EXCHANGE=SSE
TUSHARE_SYNC_BATCH_SIZE=1000
```

说明：

- `TUSHARE_ENABLED=true` 后可启用证券主表、交易日历、A 股日线和复权因子同步
- 当前设计是 “Tushare -> MySQL 标准表 -> FastAPI 业务层”，不会直接把 Tushare 暴露给前端 API

### 3. 启动后端

```bash
cd backend
uvicorn app.main:app --reload
```

后端入口：

- [backend/app/main.py](/D:/javaproject/proana/backend/app/main.py)

启动时会：

- 按 `.env` 决定连接 MySQL 还是 SQLite
- 在 MySQL 模式下按配置自动建库
- 自动执行 `create_all`

## SQLite 迁移到 MySQL

如果你之前已经有 SQLite 数据，可以直接迁移：

```bash
cd backend
python scripts/migrate_sqlite_to_mysql.py ^
  --sqlite-url sqlite:///backend/data/proana.db ^
  --mysql-url mysql+pymysql://root:root@127.0.0.1:3306/proana?charset=utf8mb4
```

如果目标 MySQL 里已有旧数据，想先清空再导入：

```bash
cd backend
python scripts/migrate_sqlite_to_mysql.py ^
  --sqlite-url sqlite:///backend/data/proana.db ^
  --mysql-url mysql+pymysql://root:root@127.0.0.1:3306/proana?charset=utf8mb4 ^
  --truncate-target
```

迁移脚本位置：

- [backend/scripts/migrate_sqlite_to_mysql.py](/D:/javaproject/proana/backend/scripts/migrate_sqlite_to_mysql.py)

当前迁移顺序：

- `users`
- `auth_sessions`
- `user_preferences`
- `portfolios`
- `portfolio_profiles`
- `holdings`
- `price_snapshots`
- `ai_reports`
- `portfolio_daily_snapshots`
- `holding_daily_snapshots`
- `risk_events`
- `notifications`

## 启动项目

### 后端

```bash
cd backend
uvicorn app.main:app --reload
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

默认地址：

- 前端：`http://127.0.0.1:5173`
- 后端：`http://127.0.0.1:8000`
- API 文档：`http://127.0.0.1:8000/docs`

## 当前接口

### 鉴权

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `POST /api/auth/logout`

### 组合

- `POST /api/portfolios`
- `GET /api/portfolios`
- `GET /api/portfolios/{portfolio_id}`
- `PUT /api/portfolios/{portfolio_id}`
- `DELETE /api/portfolios/{portfolio_id}`

### 持仓

- `POST /api/holdings`
- `GET /api/holdings/{holding_id}`
- `PUT /api/holdings/{holding_id}`
- `DELETE /api/holdings/{holding_id}`

### 分析 / 日报

- `GET /api/dashboard/summary`
- `POST /api/reports/generate/{portfolio_id}`
- `GET /api/reports/{portfolio_id}`
- `GET /api/reports/detail/{report_id}`
- `GET /api/reports/history/{portfolio_id}`

### 快照 / 风险事件

- `GET /api/events/{portfolio_id}`
- `GET /api/snapshots/portfolio/{portfolio_id}`

### 提醒 / 设置

- `GET /api/notifications`
- `POST /api/notifications/{notification_id}/read`
- `POST /api/notifications/read-all`
- `GET /api/settings`
- `PUT /api/settings`

## 分析引擎设计

当前实现遵循你的 PRD 思路：

先用规则层算结构化数据，再让 LLM 负责解释。

当前规则层已经覆盖：

1. 收益归因
   - 每只持仓盈亏贡献
   - 主要贡献 / 主要拖累
2. 集中度
   - 第一大持仓占比
   - 前三大持仓占比
3. 行业集中度
   - 最大行业暴露
4. 波动暴露
   - 高波动仓位占比
5. 回撤
   - 基于组合快照计算阶段回撤
6. 风险评分
   - 集中度
   - 行业失衡
   - 波动暴露
   - 回撤
   - 持仓分散度

新增落库能力：

7. 价格快照
   - 每次生成日报时落一份 `price_snapshots`
8. 持仓快照
   - 每次生成日报时落一份 `holding_daily_snapshots`
9. 风险事件
   - 每次生成日报时根据风险旗标、明日关注和真实财报 / 宏观事件生成 `risk_events`

当前已经增强：

- `holding_daily_snapshots` 会优先参与日度收益归因，尽量剔除加减仓带来的资金流干扰
- `portfolio_daily_snapshots` 会参与周度表现和阶段回撤计算
- `price_snapshots` 现在会同步记录 `open/high/low/close/prev_close/volume`
- 真实事件会同时进入 `risk_events`、日报 `risk_alerts` 和站内提醒

当前自然语言日报结构：

- 今日结论
- 收益归因
- 结构体检
- 风险提醒
- 明日关注
- 一句话建议

## AI 日报说明

默认模式：

- 规则模板生成

可选模式：

- 接入 LLM 后生成更自然的中文日报

相关环境变量：

```env
LLM_ENABLED=true
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=your_api_key
LLM_MODEL=gpt-4.1-mini
LLM_TIMEOUT=20
LLM_REPORT_SYSTEM_PROMPT=你是一名专业、克制的投资账户分析助手。\n你只基于给定的组合数据输出日报，不能编造缺失事实。\n要求：\n1. 先结论后依据。\n2. 以组合层分析为主，不要退化为单票点评。\n3. 不承诺收益，不给刚性交易指令。\n4. 遇到数据不充分时要明确写出不确定性。\n5. 输出必须是 JSON，不要加 Markdown 代码块。
LLM_REPORT_USER_PROMPT_PREFIX=请根据以下组合数据生成一份中文日报，并严格输出 JSON，字段包括：headline, summary, conclusion, attribution, structure_check, risk_alerts, tomorrow_focus, one_line_suggestion。
LLM_REPORT_STYLE_CONSTRAINTS=语言专业克制，不使用梭哈、起飞、稳赚等表达。||先给结论，再给依据。||不要输出明确买卖指令。
```

说明：

- `LLM_REPORT_SYSTEM_PROMPT` 用 `\n` 表示换行
- `LLM_REPORT_STYLE_CONSTRAINTS` 用 `||` 分隔多条约束
- 修改 `.env` 后重启后端即可生效

策略说明：

- 有 LLM：优先生成自然语言日报
- 无 LLM：自动回退规则模板
- 模型异常：保底输出结构化日报，不让主链路中断

## 真实行情说明

当前已经预留真实行情接入能力：

```env
MARKET_DATA_ENABLED=true
MARKET_DATA_PROVIDER=yahoo
MARKET_DATA_TIMEOUT=8
MARKET_DATA_USER_AGENT=Mozilla/5.0
```

当前行为：

- 能取到实时价格时优先使用实时行情
- 没有实时行情时可使用手动价
- 手动价也没有时会回退模拟快照，方便 MVP 流程验证

## Admin A股同步行情逻辑

这部分描述的是 `admin` 管理页里“定时任务 -> A股收盘后行情同步”这条链路的真实执行逻辑。

任务入口：

- 预置任务名：`A股收盘后行情同步`
- `job_type = sync_a_holdings_prices`
- 这条任务不是“全市场 A 股批量同步”，而是“按当前持仓逐条回填行情”

执行顺序：

1. 先归档同步前的旧持仓状态
2. 再回填 A股 / 基金持仓行情
3. 然后同步基准指数行情
4. 最后基于最新行情重建快照
5. 更新任务最后执行结果

### 1. 持仓筛选范围

这条任务先从 `holdings` 表中筛选待同步数据，筛选条件是：

- `Holding.market in ['A股', '基金']`

说明：

- 所谓“A股同步”并不只同步 A 股，还会把基金一起带上
- 这条任务只处理当前已经录入的持仓，不会去拉全市场所有 A 股

### 2. 归档同步前旧状态

在真正拉行情之前，任务会先执行 `archive_holdings_to_snapshots()`，把“同步前”的旧状态写入历史快照表。

归档时的组合层过滤条件：

- 遍历全部 `Portfolio`
- 如果 `portfolio.holdings` 为空，则跳过该组合

归档时的持仓层计算口径：

- `close_price = holding.manual_latest_price or holding.cost_price`
- `prev_close = holding.manual_prev_close or close_price`
- `quantity = max(holding.quantity, 0)`

归档时的持仓层筛选条件：

- 只有 `holding.trade_date` 不为空，才会写 `holding_daily_snapshots`
- 如果 `holding.trade_date` 为空，说明这条持仓还没有可归档的行情日期，会直接跳过

归档写表规则：

- `holding_daily_snapshots`
  - 唯一口径：`holding_id + trade_date`
- `portfolio_daily_snapshots`
  - 只有当该组合至少有一条 holding 被成功归档时才会写入
  - `snapshot_date = max(h.trade_date for h in holdings if h.trade_date)`
  - 如果该组合没有可用 `trade_date`，默认用 `today`
  - `summary = 归档快照`

这一步的目的不是更新最新状态，而是保留同步前的历史截面。

### 3. A股 / 基金持仓行情回填

归档完成后，任务会对筛选出的持仓逐条执行 `backfill_holding_price(holding)`。

每条持仓的公共前置逻辑：

- 先根据 `symbol + market` 获取 `ts_code`
- 只要拿到有效 quote，就会先写 `price_snapshots`
- 如果存在 `ts_code`，再补写 `security_price_daily`
- 最后回写 `holding.manual_latest_price`、`holding.manual_prev_close`、`holding.trade_date`

#### A股持仓取价顺序

1. 先走 `AkShare`
2. 如果没取到，再走 `Tushare` 最近 5 天日线，取最新一条

关键判断条件：

- 如果 `quote` 为空，或者 `quote.close` 为空，则本条回填失败
- `trade_date = quote.trade_date or today`
- 只有 `ts_code` 存在时，才会补写 `security_price_daily`

#### 基金持仓取价顺序

1. 先走 `AkShare`
2. 如果没取到，再走 `Tushare fund_daily` 最近 5 天数据

### 4. 回填成功不等于 updated

任务返回的“updated 数量”不是简单统计“回填成功条数”，而是用下面这个条件判断：

- `ok and (price_changed or date_changed)`

说明：

- 如果本条持仓成功取到行情，但价格和交易日都没有变化，会被记为 `no_change`
- 只有“价格变了”或者“交易日变了”，才会被统计进 `updated`
- 如果行情获取失败，则记为 `failed`

### 5. 基准行情同步

持仓回填完成后，任务会继续执行 `sync_benchmark_quotes(days=30)`。

基准筛选条件：

- 只同步 `benchmark_info` 表中 `is_active = True` 的基准
- 当前这条 A股同步任务没有传 `markets` 过滤条件
- 因此实际会同步“全部 active 基准”，不只 A 股基准

基准行情来源：

- A 股基准：走 `AkShare` 指数日线
- 港股 / 美股基准：走 `yfinance`

基准写表规则：

- `benchmark_quotes`
  - 唯一口径：`benchmark_id + trade_date`
- `price_snapshots`
  - 同步写入一份对应基准的价格快照

如果 `benchmark_info` 中没有任何 active 基准，这一步会返回 `skipped`，不会中断整条任务。

### 6. 用最新行情重建快照

基准同步完成后，任务会执行 `build_latest_snapshots()`。

这一步和前面的“归档旧状态”不是一回事：

- 前面的归档，保留的是“同步前”的旧状态
- 这里重建的，是“同步后”的最新状态

重建时的组合层过滤条件：

- 遍历全部 `Portfolio`
- 如果 `portfolio.holdings` 为空，则跳过

重建时的持仓层筛选条件：

- 对每条 holding，去 `price_snapshots` 查询最新价格
- 查询条件：
  - `PriceSnapshot.symbol == h.symbol`
  - `PriceSnapshot.market == h.market`
  - 按 `trade_date desc` 取 1 条
- 如果某条 holding 查不到 `price_snapshot`，则不进入最新快照
- 如果整个组合一条可用 holding 都没有，则该组合不生成最新快照

重建写表规则：

- `snapshot_date = max(p.trade_date for p in holding_prices)`
- 写 `holding_daily_snapshots`
- 写 `portfolio_daily_snapshots`
- `summary = 自动快照`

### 7. 基准收益计算条件

在重建组合快照时，系统会计算 `benchmark_return_pct`，条件如下：

- `portfolio.benchmark` 不能为空
- 必须能在 `benchmark_info` 中找到 `name == portfolio.benchmark` 且 `is_active = True` 的基准
- 必须能在 `price_snapshots` 中找到该基准的起始价格和结束价格

如果以上条件不满足，`benchmark_return_pct` 会为空，不会强行计算。

### 8. 任务最终结果怎么组成

页面上看到的任务执行摘要，实际上由 4 部分拼接而成：

1. 归档写了多少条
2. 行情更新了多少条
3. 基准插入 / 更新了多少条
4. 最新快照写了多少条

可以把这条任务概括为：

`先筛出 A股 / 基金持仓 -> 先归档同步前状态 -> 再逐条回填最新行情 -> 再同步全部 active 基准 -> 最后基于最新行情重建快照`

## 按阶段推进建议

### 第 1 阶段：静态 MVP

目标：

- 组合列表
- 持仓录入
- 假数据分析页
- AI 日报页

当前状态：

- 基本完成

### 第 2 阶段：接真实行情数据

目标：

- 股票价格
- 日涨跌
- 行业信息
- 财报日期

建议下一步：

- 已接真实财报 / 宏观事件源到 `risk_events`
- 已把 `price_snapshots`、`holding_daily_snapshots` 用于更完整的收益归因与回撤分析
- 下一步更适合继续补更稳定的行情 provider 和更丰富的事件类型

### 第 3 阶段：接分析引擎

目标：

- 收益归因
- 风险评分
- 集中度判断

当前状态：

- 已有第一版规则分析引擎
- 已有独立快照和独立风险事件落库
- 后续可以继续增强归因和评分公式

### 第 4 阶段：接 LLM

目标：

- 生成自然语言日报
- 历史日报归档
- 个性化表达

当前状态：

- 已支持 OpenAI 兼容 LLM 接口
- 已支持失败回退规则模板

## 最先该验证的 3 个问题

### 1. 用户会不会愿意录入

这决定产品能不能活下来。

当前已经做的方向：

- 新建组合页做轻量化
- 支持模板组合
- 支持快速新增持仓

### 2. 日报有没有阅读价值

日报必须让用户感觉：

“这不是在重复行情，而是真的帮我看懂了账户。”

所以当前实现会优先解释：

- 涨跌主要来自谁
- 组合是不是歪了
- 风险是不是在变大

### 3. 能不能形成习惯

目标不是偶尔打开，而是每天打开一次。

所以首页现在重点强化：

- 今日一句话
- 今日风险变化
- 今日最该看什么
- 最新提醒

## 当前限制

这版已经能跑通主链路，但仍有几个明确边界：

- 还没有券商直连
- 还没有接解禁 / 分红 / 公司行动等更丰富的事件源
- 还没有周报 / 月报
- 还没有 AI 问答和模拟调仓

## 这版最适合继续做什么

如果继续按你的 PRD 往前推进，建议优先级是：

1. 接更稳定的正式行情 provider，并补历史价格回填
2. 继续增强分析引擎，补更细的行业归因与资金流拆解
3. 扩展 `risk_events` 到解禁、分红、公司行动等事件类型
4. 再把 LLM 个性化表达做深

这样会更符合这款产品的正确路线：

先把“用户自己的组合日报 + 账户体检工具”做扎实，再去扩功能边界。
