<script setup>
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { portfolioApi, reportApi } from "../api";
import MetricCard from "../components/MetricCard.vue";
import { formatPercentNumber } from "../utils/format";
import { emitWorkspaceRefresh, setSelectedPortfolioId } from "../workspace";

const props = defineProps({
  portfolioId: { type: String, required: true }
});

const router = useRouter();
const loading = ref(true);
const error = ref("");
const detail = ref(null);

const maxThemeExposure = computed(() => Math.max(0, ...(detail.value?.industry_data?.map((item) => item.value) || [0])));

async function loadRiskPage() {
  loading.value = true;
  error.value = "";
  try {
    setSelectedPortfolioId(props.portfolioId);
    detail.value = await portfolioApi.detail(props.portfolioId);
  } catch (err) {
    error.value = err.message || "加载风险中心失败";
  } finally {
    loading.value = false;
  }
}

async function generateRiskView() {
  try {
    await reportApi.generate(props.portfolioId);
    emitWorkspaceRefresh();
    await loadRiskPage();
  } catch (err) {
    window.alert(err.message || "生成专项体检失败");
  }
}

watch(() => props.portfolioId, loadRiskPage, { immediate: true });
</script>

<template>
  <div class="page-stack">
    <section class="page-hero">
      <div>
        <p class="page-eyebrow">Risk Center</p>
        <h1>风险中心</h1>
        <p>把风险拆成可以理解、可以行动的模块，而不是只给一个抽象分数。</p>
      </div>
      <div class="hero-actions">
        <button class="ghost-btn" type="button" @click="router.push({ name: 'portfolio-detail', params: { portfolioId } })">查看持仓</button>
        <button class="primary-btn" type="button" @click="generateRiskView">生成专项体检</button>
      </div>
    </section>

    <div class="pill-row">
      <span class="pill active">综合评分</span>
      <span class="pill">集中度</span>
      <span class="pill">主题暴露</span>
      <span class="pill">事件敏感度</span>
    </div>

    <div v-if="error" class="inline-banner">{{ error }}</div>

    <div v-if="loading" class="workspace-placeholder">
      <h3>正在计算风险模块</h3>
      <p>集中度、主题暴露和阶段回撤会拆开给出。</p>
    </div>

    <template v-else-if="detail">
      <div class="metric-grid">
        <MetricCard title="综合风险" :value="`${detail.metrics.risk_score} / 100`" :subtitle="detail.metrics.risk_label" />
        <MetricCard title="最大主题暴露" :value="formatPercentNumber(maxThemeExposure)" subtitle="需要结合风格理解" />
        <MetricCard title="阶段回撤" :value="`${detail.drawdown.toFixed(2)}%`" subtitle="回撤是最真实的舒适度指标" />
        <MetricCard title="重点事件" :value="`${detail.watch_items.length} 项`" subtitle="建议纳入日报重点" />
      </div>

      <div class="analysis-grid risk-module-grid">
        <article v-for="item in detail.risk_modules" :key="item.title" class="analysis-card">
          <div class="risk-row">
            <div>
              <span class="muted-text">{{ item.title }}</span>
              <h3>{{ item.score }} / 100</h3>
            </div>
            <span class="soft-badge">{{ item.score >= 75 ? "优先处理" : item.score >= 50 ? "持续关注" : "相对健康" }}</span>
          </div>
          <div class="risk-track">
            <div class="risk-track-fill" :style="{ width: `${item.score}%` }"></div>
          </div>
          <p>{{ item.desc }}</p>
          <div class="tip-box">建议动作：{{ item.action }}</div>
        </article>
      </div>

      <section v-if="detail.risk_events?.length" class="panel">
        <div class="panel-header">
          <div>
            <h2>最新风险事件</h2>
            <p>这部分会逐步承接财报、宏观数据和重点价位事件。</p>
          </div>
        </div>
        <div class="timeline-list">
          <article v-for="item in detail.risk_events.slice(0, 6)" :key="item.id" class="timeline-card">
            <div class="timeline-card-head">
              <div class="portfolio-card-title-row">
                <span class="soft-badge">{{ item.event_type }}</span>
                <span class="soft-badge">{{ item.event_level }}</span>
              </div>
            </div>
            <h3>{{ item.title }}</h3>
            <p>{{ item.content }}</p>
          </article>
        </div>
      </section>
    </template>
  </div>
</template>
