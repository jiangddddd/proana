<script setup>
import { computed, reactive, watch } from "vue";

const props = defineProps({
  open: { type: Boolean, default: false },
  initialValue: { type: Object, default: null },
  saving: { type: Boolean, default: false }
});

const emit = defineEmits(["close", "submit"]);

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

const form = reactive({
  name: "",
  portfolio_type: "",
  benchmark: "",
  risk_preference: "中性",
  financing_liability: 0,
  target_market: "",
  investment_style: ""
});

const benchmarkOptions = computed(() => {
  if (!form.target_market) {
    return Array.from(new Set(Object.values(benchmarkOptionsByMarket).flat()));
  }
  return benchmarkOptionsByMarket[form.target_market] || [];
});
const currencyUnitLabel = computed(() => currencyUnitByTargetMarket[form.target_market] || "人民币");

watch(
  () => props.open,
  () => {
    const value = props.initialValue || {};
    form.name = value.name || "";
    form.portfolio_type = value.portfolio_type || "";
    form.benchmark = value.benchmark || "";
    form.risk_preference = value.risk_preference || "中性";
    form.financing_liability = value.financing_liability ?? 0;
    form.target_market = value.target_market || "";
    form.investment_style = value.investment_style || "";
  },
  { immediate: true }
);

watch(
  () => form.target_market,
  (market) => {
    const allowed = benchmarkOptionsByMarket[market] || [];
    if (form.benchmark && allowed.length && !allowed.includes(form.benchmark)) {
      form.benchmark = "";
    }
  }
);

function handleSubmit() {
  emit("submit", { ...form });
}
</script>

<template>
  <div v-if="open" class="modal-backdrop" @click.self="$emit('close')">
    <div class="modal-card">
      <header class="section-head">
        <div>
          <h2>{{ initialValue ? "编辑组合" : "新建组合" }}</h2>
          <p>这里可以直接修改组合名称、目标市场、融资负债和风格设置。</p>
        </div>
      </header>

      <div class="form-grid">
        <label>
          <span>组合名称</span>
          <input v-model="form.name" type="text" placeholder="如：长线成长组合" />
        </label>
        <label>
          <span>组合类型</span>
          <select v-model="form.portfolio_type">
            <option value="">请选择组合类型</option>
            <option v-for="item in portfolioTypeOptions" :key="item" :value="item">{{ item }}</option>
          </select>
        </label>
        <label>
          <span>风险偏好</span>
          <select v-model="form.risk_preference">
            <option value="">请选择风险偏好</option>
            <option v-for="item in riskPreferenceOptions" :key="item" :value="item">{{ item }}</option>
          </select>
        </label>
        <label>
          <span>目标市场</span>
          <select v-model="form.target_market">
            <option value="">请选择目标市场</option>
            <option v-for="item in targetMarketOptions" :key="item" :value="item">{{ item }}</option>
          </select>
        </label>
        <label>
          <span>基准指数</span>
          <select v-model="form.benchmark">
            <option value="">请选择基准指数</option>
            <option v-for="item in benchmarkOptions" :key="item" :value="item">{{ item }}</option>
          </select>
        </label>
        <label>
          <span>融资负债（{{ currencyUnitLabel }}）</span>
          <input v-model="form.financing_liability" type="number" min="0" step="0.01" placeholder="默认 0" />
        </label>
      </div>

      <label class="form-grid__full">
        <span>一句话投资风格</span>
        <textarea v-model="form.investment_style" rows="4" placeholder="记录这个组合的风格、目标和约束。"></textarea>
      </label>

      <footer class="card-actions">
        <button class="btn btn-ghost" type="button" @click="$emit('close')">取消</button>
        <button class="btn btn-primary" type="button" :disabled="saving || !form.name.trim()" @click="handleSubmit">
          {{ saving ? "保存中..." : "保存组合" }}
        </button>
      </footer>
    </div>
  </div>
</template>

