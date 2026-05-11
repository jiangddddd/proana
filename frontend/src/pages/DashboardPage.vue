<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";

import { dashboardApi, reportApi } from "../api";
import EmptyState from "../components/EmptyState.vue";
import MetricCard from "../components/MetricCard.vue";
import { formatCurrencyByCode, formatPercentNumber, formatRelativeTime, formatSignedCurrencyByCode, signClass } from "../utils/format";
import { emitWorkspaceRefresh, getSelectedPortfolioId, setSelectedPortfolioId, searchState } from "../workspace";

const router = useRouter();
const loading = ref(true);
const error = ref("");
const dashboard = ref(null);
const selectedId = ref(getSelectedPortfolioId());

const searchQuery = computed(() => searchState.query.trim().toLowerCase());

const filteredPortfolios = computed(() => {
  if (!dashboard.value?.workspace_portfolios?.length) return [];
  if (!searchQuery.value) return dashboard.value.workspace_portfolios;
  return dashboard.value.workspace_portfolios.filter((item) => {
    const text = `${item.name} ${item.tag || ""} ${item.summary || ""}`.toLowerCase();
    return text.includes(searchQuery.value);
  });
});

const currencyConfigByTargetMarket = {
  A股: { code: "CNY", label: "人民币" },
  基金: { code: "CNY", label: "人民币" },
  港股: { code: "HKD", label: "港币" },
  美股: { code: "USD", label: "美元" },
  加密货币: { code: "USD", label: "美元" },
  混合: { code: "MIX", label: "多币种" }
};

const currencySummaryCards = computed(() => {
  if (!dashboard.value?.workspace_portfolios?.length) return [];
  const groups = new Map();
  for (const item of dashboard.value.workspace_portfolios) {
    const config = currencyConfigByTargetMarket[item.target_market] || currencyConfigByTargetMarket.A股;
    const key = config.code;
    if (!groups.has(key)) {
      groups.set(key, {
        code: config.code,
        label: config.label,
        value: 0,
        daily_pnl: 0,
        total_pnl: 0,
        financing_liability: 0,
        count: 0
      });
    }
    const group = groups.get(key);
    group.value += Number(item.value || 0);
    group.daily_pnl += Number(item.daily_pnl || 0);
    group.total_pnl += Number(item.total_pnl || 0);
    group.financing_liability += Number(item.financing_liability || 0);
    group.count += 1;
  }

  return Array.from(groups.values()).map((group) => ({
    title: `${group.label}资产`,
    value: group.code === "MIX" ? `${group.count} 个组合` : formatCurrencyByCode(group.value, group.code),
    subtitle:
      group.code === "MIX"
        ? "当前包含多币种组合，建议进入组合详情分别查看。"
        : `今日 ${formatSignedCurrencyByCode(group.daily_pnl, group.code)} · 累计 ${formatSignedCurrencyByCode(group.total_pnl, group.code)}`,
    tone: group.code === "MIX" ? "" : signClass(group.daily_pnl),
    details:
      group.code === "MIX"
        ? []
        : [
            { label: "总负债", value: formatCurrencyByCode(group.financing_liability, group.code) },
            { label: "净资产", value: formatCurrencyByCode(group.value - group.financing_liability, group.code) }
          ]
  }));
});

const metricCards = computed(() => {
  if (!dashboard.value) return [];
  return [
    ...currencySummaryCards.value,
    {
      title: "风险概览",
      value: `${Math.round(dashboard.value.average_risk_score || 0)} / 100`,
      subtitle: "越高越需要优先处理"
    }
  ];
});

async function loadDashboard() {
  loading.value = true;
  error.value = "";
  try {
    const summary = await dashboardApi.summary(selectedId.value);
    dashboard.value = summary;
    if (summary.selected_portfolio_id) {
      selectedId.value = summary.selected_portfolio_id;
      setSelectedPortfolioId(summary.selected_portfolio_id);
    }
  } catch (err) {
    error.value = err.message || "加载总览失败";
  } finally {
    loading.value = false;
  }
}

function openPortfolioDetail(portfolioId) {
  selectedId.value = portfolioId;
  setSelectedPortfolioId(portfolioId);
  router.push({ name: "portfolio-detail", params: { portfolioId } });
}

async function openTodayReport(portfolioId) {
  try {
    const reports = await reportApi.list(portfolioId);
    const target = reports?.[0];
    router.push(
      target
        ? { name: "portfolio-report", params: { portfolioId, reportId: target.id } }
        : { name: "portfolio-report", params: { portfolioId } }
    );
  } catch (err) {
    router.push({ name: "portfolio-report", params: { portfolioId } });
  }
}

async function quickGenerate(portfolioId) {
  try {
    await reportApi.generate(portfolioId);
    emitWorkspaceRefresh();
    await loadDashboard();
  } catch (err) {
    window.alert(err.message || "生成日报失败");
  }
}

function handleWorkspaceRefresh() {
  loadDashboard();
}

onMounted(() => {
  window.addEventListener("workspace:refresh", handleWorkspaceRefresh);
  window.addEventListener("workspace:selection", handleWorkspaceRefresh);
  loadDashboard();
});

onBeforeUnmount(() => {
  window.removeEventListener("workspace:refresh", handleWorkspaceRefresh);
  window.removeEventListener("workspace:selection", handleWorkspaceRefresh);
});
</script>

<template>
  <div class="page-stack">
    <section class="page-hero">
      <div>
        <p class="page-eyebrow">Overview</p>
        <h1>账户总览</h1>
        <p>先把今天账户发生了什么、问题在哪、下一步该看什么讲清楚，再去看个股细节。</p>
      </div>
      <div class="hero-actions">
        <button class="ghost-btn" type="button" @click="loadDashboard">更新数据</button>
        <button class="primary-btn" type="button" @click="router.push({ name: 'portfolio-create' })">新建组合</button>
      </div>
    </section>

    <div class="pill-row">
      <span class="pill active">今日概览</span>
      <span class="pill">风险变化</span>
      <span class="pill">关键事件</span>
      <span class="pill">最近日报</span>
    </div>

    <div v-if="error" class="inline-banner">{{ error }}</div>

    <div v-if="loading" class="workspace-placeholder">
      <h3>正在同步组合工作台</h3>
      <p>组合列表、提醒和今日一句话会一起回来。</p>
    </div>

    <template v-else-if="dashboard">
      <div class="metric-grid">
        <MetricCard
          v-for="item in metricCards"
          :key="item.title"
          :title="item.title"
          :value="item.value"
          :subtitle="item.subtitle"
          :tone="item.tone || ''"
          :details="item.details || []"
        />
      </div>

      <template v-if="dashboard.workspace_portfolios?.length">
        <div class="content-grid">
          <section class="panel">
            <div class="panel-header">
              <div>
                <h2>我的组合</h2>
                <p>先做组合层洞察，再做单票解释。</p>
              </div>
              <button class="ghost-btn" type="button" @click="router.push({ name: 'portfolio-create' })">新建组合</button>
            </div>

            <div v-if="filteredPortfolios.length" class="portfolio-card-list">
              <article
                v-for="item in filteredPortfolios"
                :key="item.id"
                class="workspace-portfolio-card"
                :class="{ active: item.id === dashboard.selected_portfolio_id }"
                @click="openPortfolioDetail(item.id)"
              >
                <div class="portfolio-card-main">
                  <div class="portfolio-card-title-row">
                    <h3>{{ item.name }}</h3>
                    <span class="soft-badge">{{ item.tag || "组合" }}</span>
                  </div>
                  <p>{{ item.summary }}</p>
                  <div class="portfolio-card-stats">
                    <strong>{{ formatCurrencyByCode(item.value, (currencyConfigByTargetMarket[item.target_market] || currencyConfigByTargetMarket.A股).code) }}</strong>
                    <span :class="signClass(item.daily_pnl)">
                      {{ formatSignedCurrencyByCode(item.daily_pnl, (currencyConfigByTargetMarket[item.target_market] || currencyConfigByTargetMarket.A股).code) }}（{{ formatPercentNumber(item.daily_pct) }}）
                    </span>
                    <span>累计 {{ formatPercentNumber(item.total_pct) }}</span>
                    <span>融资负债 {{ formatCurrencyByCode(item.financing_liability || 0, (currencyConfigByTargetMarket[item.target_market] || currencyConfigByTargetMarket.A股).code) }}</span>
                  </div>
                </div>

                <div class="portfolio-card-side">
                  <div class="risk-row">
                    <span>风险评分</span>
                    <strong>{{ item.risk }} · {{ item.risk_label }}</strong>
                  </div>
                  <div class="risk-track">
                    <div class="risk-track-fill" :style="{ width: `${item.risk}%` }"></div>
                  </div>
                  <div class="card-button-row">
                    <button class="ghost-btn small" type="button" @click.stop="router.push({ name: 'portfolio-detail', params: { portfolioId: item.id } })">
                      查看组合
                    </button>
                    <button class="ghost-btn small" type="button" @click.stop="openTodayReport(item.id)">
                      查看日报
                    </button>
                    <button class="primary-btn small" type="button" @click.stop="quickGenerate(item.id)">
                      生成今日日报
                    </button>
                  </div>
                </div>
              </article>
            </div>
          </section>

          <div class="side-panel-stack">
            <section class="panel">
              <div class="panel-header">
                <div>
                  <h2>本周账户表现</h2>
                  <p>从净值变化感受组合层的波动节奏。</p>
                </div>
              </div>
              <div v-if="dashboard.selected_portfolio?.performance_data?.length" class="mini-trend">
                <div
                  v-for="point in dashboard.selected_portfolio.performance_data"
                  :key="point.label"
                  class="mini-bar-item"
                >
                  <div class="mini-bar-track">
                    <div
                      class="mini-bar-fill"
                      :style="{ height: `${Math.max(18, (point.value / Math.max(...dashboard.selected_portfolio.performance_data.map((item) => item.value))) * 100)}%` }"
                    ></div>
                  </div>
                  <span>{{ point.label }}</span>
                </div>
              </div>
              <EmptyState
                v-else
                title="还没有足够的表现数据"
                body="先生成日报并形成每日快照，这里就会开始长出趋势图。"
              />
            </section>

            <section class="panel">
              <div class="panel-header">
                <div>
                  <h2>今日 AI 一句话</h2>
                  <p>首页应该让用户第一眼就知道今天最值得看什么。</p>
                </div>
              </div>

              <div v-if="dashboard.selected_portfolio" class="quote-card">
                {{ dashboard.selected_portfolio.one_line }}
              </div>

              <div v-if="dashboard.selected_portfolio?.watch_items?.length" class="watch-list">
                <article v-for="item in dashboard.selected_portfolio.watch_items" :key="item.title" class="watch-item">
                  <div>
                    <div class="watch-title-row">
                      <h4>{{ item.title }}</h4>
                      <span class="soft-badge">{{ item.type }}</span>
                    </div>
                    <p>{{ item.desc }}</p>
                  </div>
                </article>
              </div>
            </section>
          </div>
        </div>

        <section class="panel">
          <div class="panel-header">
            <div>
              <h2>最新提醒</h2>
              <p>先做站内提醒，把日报、风险和事件汇总到一个入口。</p>
            </div>
            <button class="ghost-btn" type="button" @click="router.push({ name: 'notifications' })">查看全部</button>
          </div>

          <div v-if="dashboard.notifications?.length" class="notification-preview-list">
            <article v-for="item in dashboard.notifications.slice(0, 4)" :key="item.id" class="notification-preview">
              <div class="notification-preview-head">
                <span class="soft-badge">{{ item.category }}</span>
                <small>{{ formatRelativeTime(item.created_at) }}</small>
              </div>
              <h4>{{ item.title }}</h4>
              <p>{{ item.body }}</p>
            </article>
          </div>
          <EmptyState
            v-else
            title="提醒中心暂时为空"
            body="等你生成第一篇日报或出现高风险变化后，这里会开始累积真正有用的提醒。"
          />
        </section>
      </template>

      <section v-else class="panel">
        <EmptyState
          title="还没有组合数据"
          body="先创建第一个组合，再开始录入持仓、生成日报和查看风险体检。"
        />
        <div class="card-button-row">
          <button class="primary-btn" type="button" @click="router.push({ name: 'portfolio-create' })">新建组合</button>
        </div>
      </section>
    </template>
  </div>
</template>
