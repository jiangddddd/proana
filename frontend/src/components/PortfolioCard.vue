<script setup>
import { formatCurrency, formatPercent, formatDate, signClass } from "../utils/format";

defineProps({
  card: { type: Object, required: true }
});

defineEmits(["generate"]);
</script>

<template>
  <article class="portfolio-card">
    <div class="portfolio-card__head">
      <div>
        <p class="eyebrow">{{ card.portfolio.tag || "自定义组合" }}</p>
        <h3>{{ card.portfolio.name }}</h3>
      </div>
      <span class="risk-pill" :class="`risk-pill--${card.metrics.risk_label}`">{{ card.metrics.risk_label }}</span>
    </div>

    <div class="portfolio-grid">
      <div>
        <span>总资产</span>
        <strong>{{ formatCurrency(card.metrics.total_market_value) }}</strong>
      </div>
      <div :class="signClass(card.metrics.daily_pnl)">
        <span>今日盈亏</span>
        <strong>{{ formatCurrency(card.metrics.daily_pnl) }}</strong>
      </div>
      <div :class="signClass(card.metrics.total_pnl)">
        <span>累计收益</span>
        <strong>{{ formatPercent(card.metrics.total_return) }}</strong>
      </div>
      <div>
        <span>持仓数</span>
        <strong>{{ card.metrics.holdings_count }}</strong>
      </div>
    </div>

    <p class="portfolio-summary">{{ card.ai_summary }}</p>

    <div v-if="card.latest_report" class="mini-note">
      最近日报：{{ formatDate(card.latest_report.report_date) }} · {{ card.latest_report.headline }}
    </div>

    <footer class="card-actions">
      <router-link class="btn btn-ghost" :to="`/portfolios/${card.portfolio.id}`">进入详情</router-link>
      <router-link class="btn btn-ghost" :to="`/history/${card.portfolio.id}`">历史回看</router-link>
      <button class="btn btn-primary" type="button" @click="$emit('generate', card.portfolio.id)">生成日报</button>
    </footer>
  </article>
</template>

