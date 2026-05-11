<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { holdingApi, portfolioApi } from "../api";
import { emitWorkspaceRefresh } from "../workspace";

const props = defineProps({
  portfolioId: { type: String, default: "" },
  holdingId: { type: String, default: "" }
});

const router = useRouter();
const loading = ref(false);
const error = ref("");
const searchLoading = ref(false);
const activeSearchField = ref("");
const suggestions = ref([]);
const searchRequestId = ref(0);
const activeSuggestionIndex = ref(-1);
let searchTimer = null;

const MARKET_OPTIONS = ["A股", "港股", "美股", "基金", "加密货币"];
const TAG_OPTIONS = ["核心持仓", "卫星仓", "观察仓"];
const VOLATILITY_OPTIONS = [
  { value: "low", label: "低波动" },
  { value: "medium", label: "中波动" },
  { value: "high", label: "高波动" }
];
const INDUSTRY_OPTIONS_BY_MARKET = {
  A股: ["白酒", "银行", "券商", "保险", "半导体", "人工智能", "新能源", "医药", "消费", "房地产", "有色金属"],
  港股: ["互联网", "科技", "金融", "消费", "医药", "地产", "能源", "电信服务"],
  美股: ["科技", "半导体", "人工智能", "云计算", "消费", "金融", "医药", "能源", "工业"],
  基金: ["指数基金", "宽基ETF", "行业ETF", "红利基金", "债券基金", "货币基金", "QDII基金", "混合基金"],
  加密货币: ["Layer1", "DeFi", "Meme", "AI", "基础设施", "存储", "跨链", "稳定币"]
};
const LOCKED_MARKET_BY_TARGET = {
  A股: "A股",
  港股: "港股",
  美股: "美股",
  基金: "基金",
  加密货币: "加密货币"
};
const CURRENCY_UNIT_BY_MARKET = {
  A股: "人民币",
  港股: "港币",
  美股: "美元",
  基金: "人民币",
  加密货币: "美元"
};

const form = reactive({
  portfolio_id: props.portfolioId,
  symbol: "",
  name: "",
  market: "A股",
  quantity: 0,
  cost_price: 0,
  buy_date: "",
  tag: "",
  note: "",
  industry: "",
  volatility_level: "medium",
  is_core: false,
  manual_latest_price: "",
  manual_prev_close: ""
});

const portfolioTargetMarket = ref("");
const isEditing = computed(() => Boolean(props.holdingId));
const showSuggestions = computed(() => suggestions.value.length > 0 && Boolean(activeSearchField.value));
const lockedMarket = computed(() => LOCKED_MARKET_BY_TARGET[portfolioTargetMarket.value] || "");
const marketOptions = computed(() => (lockedMarket.value ? [lockedMarket.value] : MARKET_OPTIONS));
const costCurrencyUnit = computed(() => CURRENCY_UNIT_BY_MARKET[lockedMarket.value || form.market] || "人民币");
const quantityLabel = computed(() => {
  if (lockedMarket.value === "基金" || form.market === "基金") return "持仓份额";
  if (lockedMarket.value === "加密货币" || form.market === "加密货币") return "持仓数量";
  return "持仓股数";
});
const industryOptions = computed(() => {
  const base = INDUSTRY_OPTIONS_BY_MARKET[form.market] || [];
  if (form.industry && !base.includes(form.industry)) {
    return [form.industry, ...base];
  }
  return base;
});

function clearSuggestions() {
  suggestions.value = [];
  activeSearchField.value = "";
  activeSuggestionIndex.value = -1;
}

function resolveSearchKeyword(field) {
  return field === "name" ? form.name.trim() : form.symbol.trim();
}

async function runInstrumentSearch(field) {
  const keyword = resolveSearchKeyword(field);
  if (!keyword) {
    if (activeSearchField.value === field) clearSuggestions();
    return;
  }

  const currentRequestId = ++searchRequestId.value;
  activeSearchField.value = field;
  searchLoading.value = true;
  error.value = "";
  try {
    const result = await holdingApi.searchInstruments(form.market, keyword, 8);
    if (currentRequestId !== searchRequestId.value) return;
    suggestions.value = result || [];
    activeSuggestionIndex.value = suggestions.value.length ? 0 : -1;
    error.value = "";
  } catch (err) {
    if (currentRequestId !== searchRequestId.value) return;
    suggestions.value = [];
    activeSuggestionIndex.value = -1;
    error.value = err.message || "搜索证券失败";
  } finally {
    if (currentRequestId === searchRequestId.value) {
      searchLoading.value = false;
    }
  }
}

function scheduleInstrumentSearch(field) {
  activeSearchField.value = field;
  if (searchTimer) {
    window.clearTimeout(searchTimer);
  }

  const keyword = resolveSearchKeyword(field);
  if (!keyword) {
    suggestions.value = [];
    searchLoading.value = false;
    activeSuggestionIndex.value = -1;
    error.value = "";
    return;
  }

  searchTimer = window.setTimeout(() => {
    runInstrumentSearch(field);
  }, 220);
}

function selectSuggestion(item) {
  form.symbol = item.symbol || "";
  form.name = item.name || "";
  if (item.industry) {
    form.industry = item.industry;
  }
  clearSuggestions();
}

function onSearchBlur() {
  window.setTimeout(() => {
    clearSuggestions();
  }, 150);
}

function moveSuggestion(step) {
  if (!suggestions.value.length) return;
  if (activeSuggestionIndex.value < 0) {
    activeSuggestionIndex.value = 0;
    return;
  }
  activeSuggestionIndex.value =
    (activeSuggestionIndex.value + step + suggestions.value.length) % suggestions.value.length;
}

function confirmActiveSuggestion() {
  if (activeSuggestionIndex.value < 0 || activeSuggestionIndex.value >= suggestions.value.length) return;
  selectSuggestion(suggestions.value[activeSuggestionIndex.value]);
}

function onSearchKeydown(event, field) {
  if (!showSuggestions.value || activeSearchField.value !== field) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      scheduleInstrumentSearch(field);
    }
    return;
  }

  if (event.key === "ArrowDown") {
    event.preventDefault();
    moveSuggestion(1);
    return;
  }

  if (event.key === "ArrowUp") {
    event.preventDefault();
    moveSuggestion(-1);
    return;
  }

  if (event.key === "Enter") {
    event.preventDefault();
    confirmActiveSuggestion();
    return;
  }

  if (event.key === "Escape") {
    event.preventDefault();
    clearSuggestions();
  }
}

function createPayload() {
  return {
    portfolio_id: form.portfolio_id,
    symbol: form.symbol.trim(),
    name: form.name.trim(),
    market: lockedMarket.value || form.market,
    quantity: Number(form.quantity),
    cost_price: Number(form.cost_price),
    buy_date: form.buy_date || null,
    tag: form.tag || null,
    note: form.note || null,
    industry: form.industry || null,
    volatility_level: form.volatility_level || null,
    is_core: form.is_core,
    manual_latest_price: form.manual_latest_price === "" ? null : Number(form.manual_latest_price),
    manual_prev_close: form.manual_prev_close === "" ? null : Number(form.manual_prev_close)
  };
}

async function loadPortfolioContext(portfolioId) {
  if (!portfolioId) return;
  const detail = await portfolioApi.detail(portfolioId);
  portfolioTargetMarket.value = detail.portfolio?.target_market || "";
  if (lockedMarket.value) {
    form.market = lockedMarket.value;
  }
}

async function loadHolding() {
  loading.value = true;
  error.value = "";
  try {
    if (isEditing.value) {
      const detail = await holdingApi.detail(props.holdingId);
      Object.assign(form, {
        portfolio_id: detail.portfolio_id,
        symbol: detail.symbol,
        name: detail.name,
        market: detail.market,
        quantity: detail.quantity,
        cost_price: detail.cost_price,
        buy_date: detail.buy_date || "",
        tag: detail.tag || "",
        note: detail.note || "",
        industry: detail.industry || "",
        volatility_level: detail.volatility_level || "medium",
        is_core: detail.is_core,
        manual_latest_price: detail.manual_latest_price ?? "",
        manual_prev_close: detail.manual_prev_close ?? ""
      });
      await loadPortfolioContext(detail.portfolio_id);
    } else {
      await loadPortfolioContext(form.portfolio_id);
    }
  } catch (err) {
    error.value = err.message || "加载持仓失败";
  } finally {
    loading.value = false;
  }
}

function validateForm() {
  const qty = Number(form.quantity);
  const price = Number(form.cost_price);
  if (!qty || qty <= 0) {
    error.value = `${quantityLabel.value}必须填写大于 0 的数字`;
    return false;
  }
  if (!price || price <= 0) {
    error.value = `每股持仓均价必须填写大于 0 的数字`;
    return false;
  }
  return true;
}

async function saveHolding() {
  if (!validateForm()) return;
  loading.value = true;
  error.value = "";
  try {
    if (isEditing.value) {
      await holdingApi.update(props.holdingId, createPayload());
    } else {
      await holdingApi.create(createPayload());
    }
    emitWorkspaceRefresh();
    router.push({ name: "portfolio-detail", params: { portfolioId: form.portfolio_id } });
  } catch (err) {
    error.value = err.message || "保存持仓失败";
  } finally {
    loading.value = false;
  }
}

onMounted(loadHolding);

watch(
  () => form.market,
  () => {
    if (searchTimer) {
      window.clearTimeout(searchTimer);
    }
    clearSuggestions();
  }
);

watch(
  () => lockedMarket.value,
  (value) => {
    if (value) {
      form.market = value;
    }
  },
  { immediate: true }
);

onBeforeUnmount(() => {
  if (searchTimer) {
    window.clearTimeout(searchTimer);
  }
});
</script>

<template>
  <div class="page-stack">
    <section class="page-hero">
      <div>
        <p class="page-eyebrow">Holding</p>
        <h1>{{ isEditing ? "编辑持仓" : "新增持仓" }}</h1>
        <p>第一版先支持手动录入和手动修改，把录入成本压到足够低。</p>
      </div>
      <div class="hero-actions">
        <button class="ghost-btn" type="button" @click="router.push({ name: 'portfolio-detail', params: { portfolioId: form.portfolio_id } })">返回组合</button>
      </div>
    </section>

    <section class="panel">
      <div v-if="error" class="inline-banner">{{ error }}</div>

      <div class="form-grid-modern">
        <div class="field-row">
          <label class="field autocomplete-field">
            <span>股票代码</span>
            <input
              v-model="form.symbol"
              type="text"
              placeholder="如：600519 / AAPL / 00700 / 161725"
              @focus="scheduleInstrumentSearch('symbol')"
              @input="scheduleInstrumentSearch('symbol')"
              @keydown="onSearchKeydown($event, 'symbol')"
              @blur="onSearchBlur"
            />
            <div v-if="activeSearchField === 'symbol' && (showSuggestions || searchLoading)" class="autocomplete-menu">
              <div v-if="searchLoading" class="autocomplete-empty">搜索中...</div>
              <button
                v-for="item in suggestions"
                :key="`${item.market}-${item.ts_code}`"
                :class="['autocomplete-option', { active: suggestions[activeSuggestionIndex]?.ts_code === item.ts_code }]"
                type="button"
                @mousedown.prevent="selectSuggestion(item)"
                @mouseenter="activeSuggestionIndex = suggestions.findIndex((candidate) => candidate.ts_code === item.ts_code)"
              >
                <div class="autocomplete-primary">
                  <strong>{{ item.symbol }}</strong>
                  <code>{{ item.ts_code }}</code>
                </div>
                <span>{{ item.name }}</span>
                <small>{{ item.market }}{{ item.industry ? ` · ${item.industry}` : "" }}</small>
              </button>
              <div v-if="!searchLoading && !suggestions.length" class="autocomplete-empty">未找到匹配标的</div>
            </div>
          </label>
          <label class="field autocomplete-field">
            <span>股票名称</span>
            <input
              v-model="form.name"
              type="text"
              placeholder="如：贵州茅台 / Apple / 华润啤酒 / 招商中证白酒"
              @focus="scheduleInstrumentSearch('name')"
              @input="scheduleInstrumentSearch('name')"
              @keydown="onSearchKeydown($event, 'name')"
              @blur="onSearchBlur"
            />
            <div v-if="activeSearchField === 'name' && (showSuggestions || searchLoading)" class="autocomplete-menu">
              <div v-if="searchLoading" class="autocomplete-empty">搜索中...</div>
              <button
                v-for="item in suggestions"
                :key="`${item.market}-${item.ts_code}`"
                :class="['autocomplete-option', { active: suggestions[activeSuggestionIndex]?.ts_code === item.ts_code }]"
                type="button"
                @mousedown.prevent="selectSuggestion(item)"
                @mouseenter="activeSuggestionIndex = suggestions.findIndex((candidate) => candidate.ts_code === item.ts_code)"
              >
                <div class="autocomplete-primary">
                  <strong>{{ item.name }}</strong>
                  <code>{{ item.ts_code }}</code>
                </div>
                <span>{{ item.symbol }}</span>
                <small>{{ item.market }}{{ item.industry ? ` · ${item.industry}` : "" }}</small>
              </button>
              <div v-if="!searchLoading && !suggestions.length" class="autocomplete-empty">未找到匹配标的</div>
            </div>
          </label>
        </div>

        <div class="field-row">
          <label class="field">
            <span>市场</span>
            <select v-model="form.market" :disabled="Boolean(lockedMarket)">
              <option v-for="item in marketOptions" :key="item">{{ item }}</option>
            </select>
            <small v-if="lockedMarket" class="field-hint">当前组合目标市场为 {{ portfolioTargetMarket }}，新增持仓已自动锁定为 {{ lockedMarket }}</small>
          </label>
          <label class="field">
            <span>{{ quantityLabel }}</span>
            <input v-model="form.quantity" type="number" min="0.01" step="1" />
          </label>
        </div>

        <div class="field-row">
          <label class="field">
            <span>每股持仓均价（{{ costCurrencyUnit }}）</span>
            <input v-model="form.cost_price" type="number" min="0.01" step="0.01" />
          </label>
          <label class="field">
            <span>建仓日期</span>
            <input v-model="form.buy_date" type="date" />
          </label>
        </div>

        <div class="field-row">
          <label class="field">
            <span>标签</span>
            <select v-model="form.tag">
              <option value="">请选择标签</option>
              <option v-for="item in TAG_OPTIONS" :key="item" :value="item">{{ item }}</option>
            </select>
          </label>
          <label class="field">
            <span>波动等级</span>
            <select v-model="form.volatility_level">
              <option v-for="item in VOLATILITY_OPTIONS" :key="item.value" :value="item.value">{{ item.label }}</option>
            </select>
          </label>
        </div>

        <div class="field-row">
          <label class="field">
            <span>行业</span>
            <select v-model="form.industry">
              <option value="">请选择行业</option>
              <option v-for="item in industryOptions" :key="item" :value="item">{{ item }}</option>
            </select>
          </label>
          <label class="field">
            <span>是否核心持仓</span>
            <select v-model="form.is_core">
              <option :value="false">否</option>
              <option :value="true">是</option>
            </select>
          </label>
        </div>

        <label class="field">
          <span>备注</span>
          <textarea v-model="form.note" rows="4" placeholder="记录这条持仓的角色、预期和补仓计划。"></textarea>
        </label>

        <div class="card-button-row">
          <button class="primary-btn" type="button" :disabled="loading" @click="saveHolding">
            {{ loading ? "保存中..." : isEditing ? "更新持仓" : "保存持仓" }}
          </button>
        </div>
      </div>
    </section>
  </div>
</template>
