<script setup>
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { reportApi } from "../api";
import EmptyState from "../components/EmptyState.vue";
import SparklineChart from "../components/SparklineChart.vue";
import { formatCurrency, formatDate } from "../utils/format";
import { setSelectedPortfolioId } from "../workspace";

const props = defineProps({
  portfolioId: { type: String, required: true }
});

const router = useRouter();
const history = ref(null);
const loading = ref(true);
const error = ref("");

const trendPoints = computed(() =>
  (history.value?.snapshots || []).map((item) => ({
    date: item.date,
    value: item.risk_score ?? 0
  }))
);

async function loadHistory() {
  loading.value = true;
  error.value = "";
  try {
    setSelectedPortfolioId(props.portfolioId);
    history.value = await reportApi.history(props.portfolioId);
  } catch (err) {
    error.value = err.message || "加载历史分析失败";
  } finally {
    loading.value = false;
  }
}

watch(() => props.portfolioId, loadHistory, { immediate: true });
</script>

<template>
  <div class="page-stack">
    <section class="page-hero">
      <div>
        <p class="page-eyebrow">Archive</p>
        <h1>历史日报</h1>
        <p>把每天的判断沉淀成投资决策日志，而不是只看当天行情。</p>
      </div>
      <div class="hero-actions">
        <button class="ghost-btn" type="button" @click="router.push({ name: 'portfolio-report', params: { portfolioId } })">查看今日版</button>
      </div>
    </section>

    <div v-if="error" class="inline-banner">{{ error }}</div>

    <div v-if="loading" class="workspace-placeholder">
      <h3>正在整理历史日报</h3>
      <p>快照和日报时间线会一起同步。</p>
    </div>

    <template v-else-if="history">
      <div class="content-grid">
        <section class="panel">
          <div class="panel-header">
            <div>
              <h2>趋势概览</h2>
              <p>这里看的是风险评分变化，而不只是盈亏数字。</p>
            </div>
          </div>
          <SparklineChart
            :points="trendPoints"
            :value-formatter="(value) => `${Math.round(value || 0)} / 100`"
          />
        </section>

        <section class="panel">
          <div class="panel-header">
            <div>
              <h2>日报时间线</h2>
              <p>形成长期回看的投资决策日志。</p>
            </div>
          </div>
          <div v-if="history.reports?.length" class="timeline-list">
            <article v-for="item in history.reports" :key="item.id" class="timeline-card">
              <div class="timeline-card-head">
                <div class="portfolio-card-title-row">
                  <span class="muted-text">{{ formatDate(item.report_date) }}</span>
                  <span class="soft-badge">{{ item.tone }}</span>
                  <span class="soft-badge">风险 {{ item.risk_score }}</span>
                </div>
                <button class="text-btn" type="button" @click="router.push({ name: 'portfolio-report', params: { portfolioId, reportId: item.id } })">
                  展开详情
                </button>
              </div>
              <h3>{{ item.headline }}</h3>
              <p>{{ item.text || item.summary }}</p>
            </article>
          </div>
          <EmptyState
            v-else
            title="还没有历史日报"
            body="当用户刚开始使用时，这里会先作为引导区，等第一篇日报出现后就会变成真正有价值的日志。"
          />
        </section>
      </div>

      <section class="panel">
        <div class="panel-header">
          <div>
            <h2>历史快照</h2>
            <p>用于快速回看每次生成日报时的账户规模。</p>
          </div>
        </div>
        <div v-if="history.snapshots?.length" class="snapshot-timeline">
          <article v-for="point in history.snapshots" :key="point.date" class="snapshot-line">
            <div>
              <strong>{{ point.date }}</strong>
              <p>总资产 {{ formatCurrency(point.value) }}</p>
            </div>
            <span class="soft-badge">风险 {{ point.risk_score ?? "--" }}</span>
          </article>
        </div>
      </section>

      <section v-if="history.risk_events?.length" class="panel">
        <div class="panel-header">
          <div>
            <h2>风险事件归档</h2>
            <p>让历史页不只有日报，也能回看当时真正触发了哪些风险信号。</p>
          </div>
        </div>
        <div class="timeline-list">
          <article v-for="item in history.risk_events.slice(0, 8)" :key="item.id" class="timeline-card">
            <div class="timeline-card-head">
              <div class="portfolio-card-title-row">
                <span class="soft-badge">{{ item.event_type }}</span>
                <span class="soft-badge">{{ item.event_level }}</span>
              </div>
              <span class="muted-text">{{ formatDate(item.event_date) }}</span>
            </div>
            <h3>{{ item.title }}</h3>
            <p>{{ item.content }}</p>
          </article>
        </div>
      </section>
    </template>
  </div>
</template>
