<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { holdingApi, portfolioApi, reportApi } from "../api";
import DonutChart from "../components/DonutChart.vue";
import EmptyState from "../components/EmptyState.vue";
import MetricCard from "../components/MetricCard.vue";
import PortfolioFormModal from "../components/PortfolioFormModal.vue";
import PerformanceChart from "../components/PerformanceChart.vue";
import SparklineChart from "../components/SparklineChart.vue";
import { formatCurrencyByCode, formatDate, formatPercent, formatPercentNumber, formatSignedCurrencyByCode, signClass } from "../utils/format";
import { emitWorkspaceRefresh, setSelectedPortfolioId, searchState } from "../workspace";

function getMonthName(year, month) {
  return new Date(year, month - 1).toLocaleString("zh-CN", { year: "numeric", month: "long" });
}

function buildCalendarGrid(year, month, tradeDays) {
  const daysInMonth = new Date(year, month, 0).getDate();
  const firstDay = new Date(year, month - 1, 1).getDay();
  const map = new Map(tradeDays.map((d) => [d.date, d]));
  const grid = [];
  for (let i = 0; i < firstDay; i++) {
    grid.push(null);
  }
  for (let d = 1; d <= daysInMonth; d++) {
    const dateStr = `${year}-${String(month).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
    grid.push({ day: d, date: dateStr, info: map.get(dateStr) });
  }
  return grid;
}

const props = defineProps({
  portfolioId: { type: String, required: true }
});

const router = useRouter();
const detail = ref(null);
const loading = ref(true);
const error = ref("");
const editOpen = ref(false);
const savingPortfolio = ref(false);
const portfolioOptions = ref([]);
const tradeCalendar = ref([]);
const tradeCalendarLoading = ref(false);
const tradeCalendarYear = ref(new Date().getFullYear());
const tradeCalendarMonth = ref(new Date().getMonth() + 1);
const currencyConfigByTargetMarket = {
  A股: { code: "CNY", label: "人民币" },
  基金: { code: "CNY", label: "人民币" },
  港股: { code: "HKD", label: "港币" },
  美股: { code: "USD", label: "美元" },
  加密货币: { code: "USD", label: "美元" },
  混合: { code: "CNY", label: "人民币" }
};

const searchQuery = computed(() => searchState.query.trim().toLowerCase());

const filteredHoldings = computed(() => {
  if (!detail.value?.holdings?.length) return [];
  if (!searchQuery.value) return detail.value.holdings;
  return detail.value.holdings.filter((item) => {
    const text = `${item.symbol} ${item.name} ${item.industry || ""} ${item.tag || ""}`.toLowerCase();
    return text.includes(searchQuery.value);
  });
});

const positiveCount = computed(
  () => filteredHoldings.value.filter((item) => item.total_pnl >= 0).length || 0
);
const maxIndustryExposure = computed(
  () => Math.max(0, ...(detail.value?.industry_data?.map((item) => item.value) || [0]))
);
const detailCurrencyCode = computed(
  () => currencyConfigByTargetMarket[detail.value?.portfolio?.target_market]?.code || "CNY"
);

async function loadDetail() {
  loading.value = true;
  error.value = "";
  try {
    const [payload, portfolios] = await Promise.all([
      portfolioApi.detail(props.portfolioId),
      portfolioApi.list()
    ]);
    detail.value = payload;
    portfolioOptions.value = portfolios?.map((item) => item.portfolio || item) || [];
    setSelectedPortfolioId(props.portfolioId);
    await loadTradeCalendar();
  } catch (err) {
    error.value = err.message || "加载组合详情失败";
  } finally {
    loading.value = false;
  }
}

async function loadTradeCalendar() {
  tradeCalendarLoading.value = true;
  try {
    tradeCalendar.value = await portfolioApi.tradeCalendar(
      props.portfolioId,
      tradeCalendarYear.value,
      tradeCalendarMonth.value
    );
  } catch (err) {
    tradeCalendar.value = [];
  } finally {
    tradeCalendarLoading.value = false;
  }
}

function prevCalendarMonth() {
  if (tradeCalendarMonth.value === 1) {
    tradeCalendarMonth.value = 12;
    tradeCalendarYear.value -= 1;
  } else {
    tradeCalendarMonth.value -= 1;
  }
  loadTradeCalendar();
}

function nextCalendarMonth() {
  if (tradeCalendarMonth.value === 12) {
    tradeCalendarMonth.value = 1;
    tradeCalendarYear.value += 1;
  } else {
    tradeCalendarMonth.value += 1;
  }
  loadTradeCalendar();
}

const calendarGrid = computed(() =>
  buildCalendarGrid(tradeCalendarYear.value, tradeCalendarMonth.value, tradeCalendar.value)
);

const targetMarketLabel = computed(() => {
  const market = detail.value?.portfolio?.target_market || "A股";
  return { A股: "A股", 港股: "港股", 美股: "美股", 基金: "基金", 混合: "混合" }[market] || market;
});

async function generateReport() {
  try {
    await reportApi.generate(props.portfolioId);
    emitWorkspaceRefresh();
    await loadDetail();
  } catch (err) {
    window.alert(err.message || "生成日报失败");
  }
}

async function savePortfolio(payload) {
  savingPortfolio.value = true;
  error.value = "";
  try {
    await portfolioApi.update(props.portfolioId, {
      name: payload.name,
      portfolio_type: payload.portfolio_type || null,
      benchmark: payload.benchmark || null,
      risk_preference: payload.risk_preference || null,
      financing_liability: Number(payload.financing_liability || 0),
      target_market: payload.target_market || null,
      investment_style: payload.investment_style || null
    });
    editOpen.value = false;
    emitWorkspaceRefresh();
    await loadDetail();
  } catch (err) {
    error.value = err.message || "更新组合失败";
  } finally {
    savingPortfolio.value = false;
  }
}

async function removeHolding(holding) {
  if (!window.confirm(`确认删除持仓 ${holding.name} 吗？`)) return;
  try {
    await holdingApi.remove(holding.id);
    emitWorkspaceRefresh();
    await loadDetail();
  } catch (err) {
    window.alert(err.message || "删除持仓失败");
  }
}

onMounted(loadDetail);
watch(() => props.portfolioId, loadDetail);
</script>

<template>
  <div class="page-stack">
    <div v-if="error" class="inline-banner">{{ error }}</div>

    <div v-if="loading" class="workspace-placeholder">
      <h3>正在整理组合详情</h3>
      <p>持仓结构、图表和 AI 分析区会一起返回。</p>
    </div>

    <template v-else-if="detail">
      <section class="page-hero">
        <div>
          <p class="page-eyebrow">Portfolio</p>
          <h1>{{ detail.portfolio.name }}</h1>
          <div class="hero-metrics">
            <div class="hero-metric">
              <span class="hero-metric-label">总市值</span>
              <span class="hero-metric-value">{{ formatCurrencyByCode(detail.metrics.total_market_value, detailCurrencyCode) }}</span>
            </div>
            <div class="hero-metric">
              <span class="hero-metric-label">今日</span>
              <span class="hero-metric-value" :class="signClass(detail.metrics.daily_return)">{{ formatSignedCurrencyByCode(detail.metrics.daily_pnl, detailCurrencyCode) }}（{{ formatPercent(detail.metrics.daily_return) }}）</span>
            </div>
            <div class="hero-metric">
              <span class="hero-metric-label">融资负债</span>
              <span class="hero-metric-value">{{ formatCurrencyByCode(detail.portfolio.financing_liability || 0, detailCurrencyCode) }}</span>
            </div>
            <div class="hero-metric">
              <span class="hero-metric-label">净资产</span>
              <span class="hero-metric-value">{{ formatCurrencyByCode(detail.metrics.total_market_value - (detail.portfolio.financing_liability || 0), detailCurrencyCode) }}</span>
            </div>
            <div class="hero-metric">
              <span class="hero-metric-label">基准</span>
              <span class="hero-metric-value">{{ detail.portfolio.benchmark || "未设置" }}</span>
            </div>
          </div>
        </div>
        <div class="hero-actions">
          <button class="ghost-btn" type="button" @click="editOpen = true">编辑组合</button>
          <button class="ghost-btn" type="button" @click="router.push({ name: 'history', params: { portfolioId } })">历史日报</button>
          <button class="ghost-btn" type="button" @click="router.push({ name: 'portfolio-report', params: { portfolioId } })">查看日报</button>
          <button class="primary-btn" type="button" @click="router.push({ name: 'holding-create', params: { portfolioId } })">新增持仓</button>
        </div>
      </section>

      <div class="pill-row">
        <button
          v-for="item in portfolioOptions"
          :key="item.id"
          class="pill-button"
          :class="{ active: item.id === portfolioId }"
          type="button"
          @click="router.push({ name: 'portfolio-detail', params: { portfolioId: item.id } })"
        >
          {{ item.name }}
        </button>
      </div>

      <div class="pill-row">
        <span class="pill active">全部持仓</span>
        <span class="pill">核心持仓</span>
        <span class="pill">高波动</span>
        <span class="pill">风险拖累</span>
      </div>

      <div class="metric-grid">
        <MetricCard
          title="累计收益"
          :value="formatSignedCurrencyByCode(detail.metrics.total_pnl, detailCurrencyCode)"
          :subtitle="`收益率 ${formatPercent(detail.metrics.total_return)}`"
          :tone="signClass(detail.metrics.total_pnl)"
        />
        <MetricCard title="当前回撤" :value="`${detail.drawdown.toFixed(2)}%`" subtitle="回撤比单日涨跌更能反映持有体验" />
        <MetricCard
          title="正收益持仓"
          :value="`${positiveCount} / ${detail.holdings.length}`"
          subtitle="看结构比看个数更重要"
        />
        <MetricCard title="风险评分" :value="`${detail.metrics.risk_score} / 100`" :subtitle="detail.metrics.risk_label" />
      </div>

      <div v-if="detail.metrics.data_quality_notes?.length" class="inline-banner">
        <strong>数据提示</strong>
        <ul>
          <li v-for="note in detail.metrics.data_quality_notes" :key="note">{{ note }}</li>
        </ul>
      </div>

      <div class="content-grid">
        <section class="panel">
          <div class="panel-header">
            <div>
              <h2>持仓明细</h2>
              <p>既看单票，也看它在整个账户里的位置。</p>
            </div>
            <div class="card-button-row">
              <button class="ghost-btn small" type="button" @click="generateReport">生成今日日报</button>
              <button class="primary-btn small" type="button" @click="router.push({ name: 'holding-create', params: { portfolioId } })">添加持仓</button>
            </div>
          </div>

          <div v-if="filteredHoldings.length" class="table-shell">
            <table class="data-table holding-table">
              <thead>
                <tr>
                  <th>标的</th>
                  <th>交易日期</th>
                  <th>股数</th>
                  <th>成本</th>
                  <th>交易日收盘价</th>
                  <th>交易日涨跌幅</th>
                  <th>交易日盈亏</th>
                  <th>累计盈亏</th>
                  <th>仓位</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in filteredHoldings" :key="item.id">
                  <td>
                    <div class="stock-cell">
                      <div class="portfolio-card-title-row">
                        <strong>{{ item.symbol }}</strong>
                        <span v-if="item.is_core" class="soft-badge">核心</span>
                      </div>
                      <p>{{ item.name }}</p>
                    </div>
                  </td>
                  <td>{{ item.trade_date ? formatDate(item.trade_date) : "--" }}</td>
                  <td>{{ item.quantity }}</td>
                  <td>{{ formatCurrencyByCode(item.cost_price, detailCurrencyCode) }}</td>
                  <td>{{ formatCurrencyByCode(item.current_price, detailCurrencyCode) }}</td>
                  <td>
                    <span :class="signClass(item.daily_change)">{{ formatPercent(item.daily_change) }}</span>
                  </td>
                  <td>
                    <span :class="signClass(item.daily_pnl)">{{ formatSignedCurrencyByCode(item.daily_pnl, detailCurrencyCode) }}</span>
                  </td>
                  <td>
                    <strong :class="signClass(item.total_pnl)">{{ formatSignedCurrencyByCode(item.total_pnl, detailCurrencyCode) }}</strong>
                    <p :class="signClass(item.total_return)">{{ formatPercent(item.total_return) }}</p>
                  </td>
                  <td>{{ formatPercent(item.position_ratio) }}</td>
                  <td>
                    <div class="card-button-row compact">
                      <button class="ghost-btn small" type="button" @click="router.push({ name: 'holding-edit', params: { holdingId: item.id } })">编辑</button>
                      <button class="ghost-btn small" type="button" @click="removeHolding(item)">删除</button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <EmptyState
            v-else
            title="这个组合还没有持仓"
            body="先添加第一只股票，日报、风险体检和历史分析才会真正开始工作。"
          />
        </section>

        <div class="side-panel-stack">
          <section class="panel">
            <div class="panel-header">
              <div>
                <h2>{{ targetMarketLabel }}交易日历</h2>
                <p>当月开市与休市安排</p>
              </div>
            </div>
            <div class="trade-calendar">
              <div class="trade-calendar-head">
                <button class="calendar-nav" type="button" @click="prevCalendarMonth">‹</button>
                <span class="calendar-title">{{ getMonthName(tradeCalendarYear, tradeCalendarMonth) }}</span>
                <button class="calendar-nav" type="button" @click="nextCalendarMonth">›</button>
              </div>
              <div class="trade-calendar-weekdays">
                <span v-for="w in ['日','一','二','三','四','五','六']" :key="w">{{ w }}</span>
              </div>
              <div v-if="tradeCalendarLoading" class="calendar-loading">加载中…</div>
              <div v-else class="trade-calendar-grid">
                <div
                  v-for="(cell, idx) in calendarGrid"
                  :key="idx"
                  class="trade-calendar-cell"
                  :class="{ 'is-open': cell?.info?.is_open, 'is-close': cell && !cell.info?.is_open, 'is-today': cell?.date === new Date().toISOString().slice(0,10), 'has-pnl': cell?.info?.daily_pnl != null }"
                >
                  <span v-if="cell" class="calendar-day">{{ cell.day }}</span>
                  <span v-if="cell?.info?.daily_pnl != null" class="calendar-pnl" :class="{ 'pnl-positive': cell.info.daily_pnl >= 0, 'pnl-negative': cell.info.daily_pnl < 0 }">
                    {{ cell.info.daily_pnl >= 0 ? '+' : '' }}{{ formatCurrencyByCode(cell.info.daily_pnl, detailCurrencyCode).replace(/[^0-9.,+-]/g, '') }}
                  </span>
                  <span v-else-if="cell?.info?.is_open" class="calendar-dot" />
                </div>
              </div>
              <div class="trade-calendar-legend">
                <span class="legend-dot open" /> 开市
                <span class="legend-dot close" /> 休市
              </div>
            </div>
          </section>

          <section class="panel">
            <div class="panel-header">
              <div>
                <h2>行业分布</h2>
                <p>集中不是问题，失衡才是问题。</p>
              </div>
            </div>
            <DonutChart title="行业暴露" :items="detail.industry_distribution" />
          </section>

          <section class="panel">
            <div class="panel-header">
              <div>
                <h2>收益归因</h2>
                <p>先看主要贡献，再看主要拖累。</p>
              </div>
            </div>
            <div class="bar-list">
              <article v-for="item in detail.attribution_data" :key="item.label" class="bar-list-item">
                <div class="bar-list-head">
                  <strong>{{ item.label }}</strong>
                  <span :class="signClass(item.value)">{{ formatSignedCurrencyByCode(item.value, detailCurrencyCode) }}</span>
                </div>
                <div class="bar-rail">
                  <div
                    class="bar-fill"
                    :class="{ negative: item.value < 0 }"
                    :style="{ width: `${Math.max(8, Math.abs(item.value) / Math.max(...detail.attribution_data.map((row) => Math.abs(row.value) || 1)) * 100)}%` }"
                  ></div>
                </div>
              </article>
            </div>
          </section>

          <section class="panel">
            <div class="panel-header">
              <div>
                <h2>收益曲线</h2>
                <p>累计收益率走势。基准：{{ detail.portfolio.benchmark || "未设置" }}</p>
              </div>
            </div>
            <PerformanceChart
              :portfolio-points="detail.performance_curve?.map((item) => ({ date: item.date.slice(5), value: item.return_pct || 0 })) || []"
              :benchmark-points="detail.performance_curve?.map((item) => ({ date: item.date.slice(5), value: item.benchmark_return_pct || 0 })) || []"
            />
          </section>

          <section class="panel">
            <div class="panel-header">
              <div>
                <h2>阶段回撤</h2>
                <p>当前最大主题暴露 {{ formatPercentNumber(maxIndustryExposure) }}</p>
              </div>
            </div>
            <SparklineChart
              :points="detail.drawdown_data.map((item) => ({ date: item.label, value: item.value }))"
              :value-formatter="(value) => `${Number(value || 0).toFixed(2)}%`"
            />
          </section>
        </div>
      </div>

      <section class="panel">
        <div class="panel-header">
          <div>
            <h2>AI 分析区</h2>
            <p>这是组合详情页里最有阅读价值的一块。</p>
          </div>
        </div>
        <div class="analysis-grid">
          <article v-for="section in detail.report_sections" :key="section.title" class="analysis-card">
            <h3>{{ section.title }}</h3>
            <p>{{ section.content }}</p>
          </article>
        </div>
      </section>
    </template>

    <PortfolioFormModal
      :open="editOpen"
      :initial-value="detail?.portfolio || null"
      :saving="savingPortfolio"
      @close="editOpen = false"
      @submit="savePortfolio"
    />
  </div>
</template>

<style scoped>
.trade-calendar {
  font-size: 13px;
}
.trade-calendar-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}
.calendar-title {
  font-weight: 600;
}
.calendar-nav {
  width: 28px;
  height: 28px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--panel-strong);
  color: var(--text);
  cursor: pointer;
}
.trade-calendar-weekdays {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  text-align: center;
  color: var(--muted);
  margin-bottom: 6px;
}
.trade-calendar-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 4px;
}
.trade-calendar-cell {
  aspect-ratio: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  background: rgba(15, 23, 42, 0.03);
  color: var(--muted);
}
.trade-calendar-cell.is-open {
  background: rgba(15, 118, 110, 0.08);
  color: var(--positive);
  font-weight: 600;
}
.trade-calendar-cell.is-close {
  background: rgba(220, 38, 38, 0.06);
  color: var(--negative);
}
.trade-calendar-cell.is-today {
  outline: 1.5px solid var(--accent);
}
.calendar-day {
  line-height: 1;
}
.calendar-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--positive);
  margin-top: 2px;
}
.calendar-loading {
  text-align: center;
  padding: 18px 0;
  color: var(--muted);
}
.calendar-pnl {
  font-size: 10px;
  font-weight: 600;
  margin-top: 2px;
  line-height: 1.2;
}
.calendar-pnl.pnl-positive {
  color: var(--positive);
}
.calendar-pnl.pnl-negative {
  color: var(--negative);
}
.trade-calendar-cell.has-pnl.is-open {
  background: rgba(15, 118, 110, 0.06);
}
.trade-calendar-legend {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 10px;
  color: var(--muted);
}
.legend-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 4px;
}
.legend-dot.open {
  background: var(--positive);
}
.legend-dot.close {
  background: var(--negative);
}
</style>
