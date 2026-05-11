<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { dashboardApi, portfolioApi } from "../api";
import { emitWorkspaceRefresh, setSelectedPortfolioId } from "../workspace";

const router = useRouter();
const loading = ref(true);
const saving = ref(false);
const error = ref("");
const helperData = ref(null);

const presetTags = ["集中度", "回撤", "财报", "宏观数据", "资金流向", "板块轮动"];
const portfolioTypeOptions = ["长线", "短线", "平衡", "实验", "价值", "成长", "红利", "指数增强"];
const benchmarkOptionsByMarket = {
  A股: ["沪深300", "中证500", "创业板指", "上证指数"],
  港股: ["恒生指数", "恒生科技指数", "恒生中国企业指数"],
  美股: ["标普500", "纳斯达克100", "道琼斯工业平均指数", "罗素2000"],
  基金: ["沪深300", "中证500", "创业板指", "上证指数"],
  加密货币: ["BTC", "ETH"]
};
const riskPreferenceOptions = ["稳健", "中性", "积极", "激进"];
const targetMarketOptions = ["A股", "港股", "美股", "基金", "加密货币"];
const currencyUnitByTargetMarket = {
  A股: "人民币",
  港股: "港币",
  美股: "美元",
  基金: "人民币",
  加密货币: "美元"
};
const defaultBenchmarkByMarket = {
  A股: "沪深300",
  港股: "恒生科技指数",
  美股: "纳斯达克100",
  基金: "沪深300",
  加密货币: "BTC"
};
const form = reactive({
  name: "",
  portfolio_type: "",
  benchmark: "",
  risk_preference: "",
  target_market: "",
  financing_liability: 0,
  investment_style: "",
  focus_tags: []
});

const benchmarkOptions = computed(() => {
  if (!form.target_market) {
    return Array.from(new Set(Object.values(benchmarkOptionsByMarket).flat()));
  }
  return benchmarkOptionsByMarket[form.target_market] || [];
});
const currencyUnitLabel = computed(() => currencyUnitByTargetMarket[form.target_market] || "人民币");
const activeTemplateName = computed(() => {
  const match = recommendedTemplates.find(
    (item) => item.name === form.name && item.target_market === form.target_market
  );
  return match?.name || "";
});

function toggleTag(tag) {
  if (form.focus_tags.includes(tag)) {
    form.focus_tags = form.focus_tags.filter((item) => item !== tag);
    return;
  }
  form.focus_tags = [...form.focus_tags, tag];
}

async function loadHelperData() {
  loading.value = true;
  error.value = "";
  try {
    helperData.value = await dashboardApi.summary();
  } catch (err) {
    error.value = err.message || "加载模板失败";
  } finally {
    loading.value = false;
  }
}

function applyTemplate(item) {
  form.name = item.name;
  form.target_market = item.target_market;
  form.portfolio_type = "平衡";
  form.risk_preference = "中性";
  form.benchmark = defaultBenchmarkByMarket[item.target_market] || "";
  if (!form.investment_style) {
    form.investment_style = "优先控制波动，追求更稳定的持有体验";
  }
}

watch(
  () => form.target_market,
  (market) => {
    const allowed = benchmarkOptionsByMarket[market] || [];
    if (form.benchmark && allowed.length && !allowed.includes(form.benchmark)) {
      form.benchmark = "";
    }
  }
);

const recommendedTemplates = [
  {
    name: "我的A股组合",
    desc: "适合跟踪A股主仓、行业配置和主题轮动。",
    tag: "A股",
    target_market: "A股"
  },
  {
    name: "我的港股组合",
    desc: "适合管理港股互联网、红利和港股主题仓位。",
    tag: "港股",
    target_market: "港股"
  },
  {
    name: "我的美股组合",
    desc: "适合记录美股核心仓位、长期配置和成长类资产。",
    tag: "美股",
    target_market: "美股"
  },
  {
    name: "我的基金组合",
    desc: "适合管理ETF、债券基金和场外基金配置。",
    tag: "基金",
    target_market: "基金"
  }
];
const defaultTemplate = recommendedTemplates[0];

async function createPortfolio(nextStep = "detail") {
  saving.value = true;
  error.value = "";
  try {
    const created = await portfolioApi.create({
      name: form.name,
      tag: form.portfolio_type || form.risk_preference || "组合",
      benchmark: form.benchmark || null,
      risk_preference: form.risk_preference || null,
      financing_liability: Number(form.financing_liability || 0),
      description: form.investment_style || null,
      portfolio_type: form.portfolio_type || null,
      target_market: form.target_market || null,
      investment_style: form.investment_style || null,
      focus_tags: form.focus_tags
    });
    setSelectedPortfolioId(created.id);
    emitWorkspaceRefresh();
    router.push(
      nextStep === "holding"
        ? { name: "holding-create", params: { portfolioId: created.id } }
        : { name: "portfolio-detail", params: { portfolioId: created.id } }
    );
  } catch (err) {
    error.value = err.message || "创建组合失败";
  } finally {
    saving.value = false;
  }
}

onMounted(async () => {
  await loadHelperData();
  applyTemplate(defaultTemplate);
});
</script>

<template>
  <div class="page-stack">
    <section class="page-hero">
      <div>
        <p class="page-eyebrow">Create</p>
        <h1>新建组合</h1>
        <p>先把最关键的字段录进去，把建组合做得顺滑，用户才会有机会形成每天看日报的习惯。</p>
      </div>
      <div class="hero-actions">
        <button class="ghost-btn" type="button" @click="router.push({ name: 'dashboard' })">返回总览</button>
      </div>
    </section>

    <div v-if="error" class="inline-banner">{{ error }}</div>

    <div v-if="loading" class="workspace-placeholder">
      <h3>正在准备创建流程</h3>
      <p>推荐模板和产品提醒会一起回来。</p>
    </div>

    <div v-else class="content-grid content-grid--create">
      <section class="panel">
        <div class="panel-header">
          <div>
            <h2>基础信息</h2>
            <p>第一版先保证能用、顺手、有一点惊喜，不把首次录入做得太重。</p>
          </div>
        </div>

        <div class="form-grid-modern">
          <label class="field">
            <span>组合名称</span>
            <input v-model="form.name" type="text" placeholder="例如：成长进攻组合 / 美股长线组合" />
          </label>

          <div class="field-row">
            <label class="field">
              <span>组合类型</span>
              <select v-model="form.portfolio_type">
                <option value="">请选择组合类型</option>
                <option v-for="item in portfolioTypeOptions" :key="item" :value="item">{{ item }}</option>
              </select>
            </label>
            <label class="field">
              <span>基准指数</span>
              <select v-model="form.benchmark">
                <option value="">请选择基准指数</option>
                <option v-for="item in benchmarkOptions" :key="item" :value="item">{{ item }}</option>
              </select>
            </label>
          </div>

          <div class="field-row">
            <label class="field">
              <span>风险偏好</span>
              <select v-model="form.risk_preference">
                <option value="">请选择风险偏好</option>
                <option v-for="item in riskPreferenceOptions" :key="item" :value="item">{{ item }}</option>
              </select>
            </label>
            <label class="field">
              <span>目标市场</span>
              <select v-model="form.target_market">
                <option value="">请选择目标市场</option>
                <option v-for="item in targetMarketOptions" :key="item" :value="item">{{ item }}</option>
              </select>
            </label>
          </div>

          <label class="field">
            <span>融资负债（{{ currencyUnitLabel }}）</span>
            <input v-model="form.financing_liability" type="number" min="0" step="0.01" placeholder="默认 0" />
          </label>

          <label class="field">
            <span>一句话投资风格</span>
            <input v-model="form.investment_style" type="text" placeholder="例如：高弹性成长，接受较高波动" />
          </label>

          <div class="field">
            <span>常看风险提醒</span>
            <div class="pill-row">
              <button
                v-for="tag in presetTags"
                :key="tag"
                class="pill-button"
                :class="{ active: form.focus_tags.includes(tag) }"
                type="button"
                @click="toggleTag(tag)"
              >
                {{ tag }}
              </button>
            </div>
          </div>

          <div class="card-button-row">
            <button class="primary-btn" type="button" :disabled="saving" @click="createPortfolio('holding')">
              {{ saving ? "保存中..." : "保存并去加持仓" }}
            </button>
            <button class="ghost-btn" type="button" :disabled="saving" @click="createPortfolio('detail')">
              仅保存草稿
            </button>
          </div>
        </div>
      </section>

      <div class="side-panel-stack">
        <section class="panel">
          <div class="panel-header">
            <div>
              <h2>推荐模板</h2>
              <p>降低第一次建组合的心理门槛。</p>
            </div>
          </div>
          <div class="card-grid">
            <article
              v-for="item in recommendedTemplates"
              :key="item.name"
              class="simple-card"
              :class="{ active: activeTemplateName === item.name }"
            >
              <div class="portfolio-card-title-row">
                <h3>{{ item.name }}</h3>
                <span class="soft-badge">{{ activeTemplateName === item.name ? "已应用" : item.tag }}</span>
              </div>
              <p>{{ item.desc }}</p>
              <button class="ghost-btn small" type="button" @click="applyTemplate(item)">
                {{ activeTemplateName === item.name ? "已应用" : "使用该模板" }}
              </button>
            </article>
          </div>
        </section>

        <section class="panel">
          <div class="panel-header">
            <div>
              <h2>产品提醒</h2>
              <p>首页最该让用户感受到的是“这不是简单重复行情”。</p>
            </div>
          </div>
          <div class="insight-list">
            <article v-for="item in helperData?.quick_insights || []" :key="item" class="insight-item">
              <p>{{ item }}</p>
            </article>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
