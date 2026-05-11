<script setup>
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { portfolioApi, reportApi } from "../api";
import EmptyState from "../components/EmptyState.vue";
import { formatCurrency, formatDate, formatPercent, formatRelativeTime, formatSignedCurrency } from "../utils/format";
import { emitWorkspaceRefresh, setSelectedPortfolioId } from "../workspace";

const props = defineProps({
  portfolioId: { type: String, required: true },
  reportId: { type: String, default: "" }
});

const router = useRouter();
const loading = ref(true);
const error = ref("");
const portfolio = ref(null);
const reportList = ref([]);
const report = ref(null);

const currentIndex = computed(() => reportList.value.findIndex((item) => item.id === report.value?.id));
const prevReport = computed(() => (currentIndex.value >= 0 ? reportList.value[currentIndex.value + 1] : null));
const nextReport = computed(() => (currentIndex.value > 0 ? reportList.value[currentIndex.value - 1] : null));
const sections = computed(() => {
  if (!report.value) return [];
  return [
    { title: "今日结论", content: report.value.conclusion },
    { title: "收益归因", content: report.value.attribution.join(" ") },
    { title: "结构体检", content: report.value.structure_check.join(" ") },
    { title: "风险提醒", content: report.value.risk_alerts.join(" ") },
    { title: "明日关注", content: report.value.tomorrow_focus.join(" ") },
    { title: "一句话建议", content: report.value.one_line_suggestion }
  ];
});

async function loadPage() {
  loading.value = true;
  error.value = "";
  try {
    setSelectedPortfolioId(props.portfolioId);
    const [portfolioDetail, reports] = await Promise.all([
      portfolioApi.detail(props.portfolioId),
      reportApi.list(props.portfolioId)
    ]);
    portfolio.value = portfolioDetail;
    reportList.value = reports;
    const targetId = props.reportId || reports?.[0]?.id;
    report.value = targetId ? await reportApi.detail(targetId) : null;
  } catch (err) {
    error.value = err.message || "加载日报失败";
  } finally {
    loading.value = false;
  }
}

async function regenerateReport() {
  try {
    await reportApi.generate(props.portfolioId);
    emitWorkspaceRefresh();
    await loadPage();
  } catch (err) {
    window.alert(err.message || "重新生成失败");
  }
}

watch(() => [props.portfolioId, props.reportId], loadPage, { immediate: true });
</script>

<template>
  <div class="page-stack">
    <div v-if="error" class="inline-banner">{{ error }}</div>

    <div v-if="loading" class="workspace-placeholder">
      <h3>正在生成日报视图</h3>
      <p>结论、收益归因和风险提醒会按固定结构排好。</p>
    </div>

    <template v-else-if="portfolio">
      <section class="page-hero">
        <div>
          <p class="page-eyebrow">Daily Report</p>
          <h1>ProAna ——个人投资者的智能资产管家</h1>
          <p>这不是在重复行情，而是解释“今天账户为什么这样、问题在哪、明天看什么”。</p>
        </div>
        <div class="hero-actions">
          <button class="ghost-btn" type="button" @click="router.push({ name: 'history', params: { portfolioId } })">查看历史</button>
          <button class="primary-btn" type="button" @click="regenerateReport">重新生成</button>
        </div>
      </section>

      <div class="pill-row">
        <span class="soft-badge">{{ portfolio.portfolio.name }}</span>
        <span class="soft-badge">{{ report ? formatDate(report.report_date) : "今日未生成" }}</span>
        <span class="soft-badge">结论优先</span>
      </div>

      <template v-if="report">
        <div v-if="report.data_notes?.length" class="inline-banner">
          <strong>数据说明</strong>
          <ul>
            <li v-for="item in report.data_notes" :key="item">{{ item }}</li>
          </ul>
        </div>

        <div class="content-grid">
          <div class="side-panel-stack">
            <section class="panel">
              <div class="panel-header">
                <div>
                  <h2>一句话总结</h2>
                  <p>{{ report.headline }}</p>
                </div>
              </div>
              <div class="quote-card">{{ report.one_line_suggestion }}</div>
            </section>

            <section class="panel">
              <div class="panel-header">
                <div>
                  <h2>明日关注</h2>
                  <p>把最值得盯的股票、价位和事件放在一起。</p>
                </div>
              </div>
              <div class="watch-list">
                <article v-for="item in report.tomorrow_focus" :key="item" class="watch-item">
                  <div>
                    <div class="watch-title-row">
                      <h4>{{ item }}</h4>
                      <span class="soft-badge">重点</span>
                    </div>
                  </div>
                </article>
              </div>
            </section>

            <section class="panel">
              <div class="panel-header">
                <div>
                  <h2>今日快照</h2>
                  <p>{{ formatRelativeTime(report.created_at) }} 生成</p>
                </div>
              </div>
              <div class="snapshot-grid">
                <article class="snapshot-card">
                  <span>今日盈亏</span>
                  <strong>{{ formatSignedCurrency(report.metrics.daily_pnl) }}</strong>
                </article>
                <article class="snapshot-card">
                  <span>风险评分</span>
                  <strong>{{ report.metrics.risk_score }} / 100</strong>
                </article>
                <article class="snapshot-card">
                  <span>累计收益率</span>
                  <strong>{{ formatPercent(report.metrics.total_return) }}</strong>
                </article>
                <article class="snapshot-card">
                  <span>总资产</span>
                  <strong>{{ formatCurrency(report.metrics.total_market_value) }}</strong>
                </article>
              </div>
            </section>
          </div>

          <section class="panel">
            <div class="panel-header">
              <div>
                <h2>日报正文</h2>
                <p>先结论，再依据，再提示风险，最后告诉用户明天该盯什么。</p>
              </div>
            </div>

            <div class="analysis-grid">
              <article v-for="section in sections" :key="section.title" class="analysis-card">
                <div class="portfolio-card-title-row">
                  <h3>{{ section.title }}</h3>
                  <button class="text-btn" type="button">复制</button>
                </div>
                <p>{{ section.content }}</p>
              </article>
            </div>
          </section>
        </div>

        <div class="card-button-row">
          <button v-if="prevReport" class="ghost-btn" type="button" @click="router.push({ name: 'portfolio-report', params: { portfolioId, reportId: prevReport.id } })">
            前一天
          </button>
          <button v-if="nextReport" class="ghost-btn" type="button" @click="router.push({ name: 'portfolio-report', params: { portfolioId, reportId: nextReport.id } })">
            后一天
          </button>
        </div>
      </template>

      <section v-else class="panel">
        <EmptyState
          title="今日日报还未生成"
          body="第一版先把“组合日报 + 账户体检”跑顺，等你生成第一篇日报后，这里就会变成真正的爽点页。"
        />
        <div class="card-button-row">
          <button class="primary-btn" type="button" @click="regenerateReport">立即生成日报</button>
        </div>
      </section>
    </template>
  </div>
</template>
