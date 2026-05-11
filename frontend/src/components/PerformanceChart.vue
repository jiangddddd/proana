<script setup>
import { computed } from "vue";

const props = defineProps({
  portfolioPoints: { type: Array, default: () => [] },
  benchmarkPoints: { type: Array, default: () => [] },
  height: { type: Number, default: 200 },
});

const width = 600;
const padding = { top: 20, bottom: 24, left: 0, right: 0 };
const chartHeight = computed(() => props.height - padding.top - padding.bottom);

const allValues = computed(() => {
  const vals = [];
  props.portfolioPoints.forEach((p) => vals.push(p.value));
  props.benchmarkPoints.forEach((p) => vals.push(p.value));
  return vals.length ? vals : [0];
});

const minValue = computed(() => Math.min(...allValues.value));
const maxValue = computed(() => Math.max(...allValues.value));
const range = computed(() => {
  const r = maxValue.value - minValue.value;
  return r === 0 ? 1 : r;
});

function buildPath(points) {
  if (!points.length) return "";
  return points
    .map((point, index) => {
      const x = points.length === 1 ? width / 2 : (index / (points.length - 1)) * width;
      const y = padding.top + chartHeight.value - ((point.value - minValue.value) / range.value) * chartHeight.value;
      return `${index === 0 ? "M" : "L"} ${x} ${y}`;
    })
    .join(" ");
}

const portfolioPath = computed(() => buildPath(props.portfolioPoints));
const benchmarkPath = computed(() => buildPath(props.benchmarkPoints));

function fmtPct(v) {
  return `${v >= 0 ? "+" : ""}${Number(v || 0).toFixed(2)}%`;
}
</script>

<template>
  <div class="perf-chart">
    <svg v-if="portfolioPoints.length" :viewBox="`0 0 ${width} ${height}`" preserveAspectRatio="none">
      <!-- 基准线 -->
      <path v-if="benchmarkPath" :d="benchmarkPath" class="line-benchmark" />
      <!-- 组合线 -->
      <path :d="portfolioPath" class="line-portfolio" />
      <!-- 零轴参考线 -->
      <line
        v-if="minValue < 0 && maxValue > 0"
        :x1="0"
        :y1="padding.top + chartHeight - ((0 - minValue) / range) * chartHeight"
        :x2="width"
        :y2="padding.top + chartHeight - ((0 - minValue) / range) * chartHeight"
        class="zero-line"
      />
    </svg>
    <div v-else class="empty-mini">生成首篇日报后会出现收益曲线。</div>

    <div v-if="portfolioPoints.length" class="perf-labels">
      <span>{{ portfolioPoints[0]?.date }}</span>
      <span class="legend">
        <span class="dot portfolio" />组合 {{ fmtPct(portfolioPoints[portfolioPoints.length - 1]?.value) }}
        <span v-if="benchmarkPoints.length" class="dot benchmark" />基准 {{ fmtPct(benchmarkPoints[benchmarkPoints.length - 1]?.value) }}
      </span>
      <span>{{ portfolioPoints[portfolioPoints.length - 1]?.date }}</span>
    </div>
  </div>
</template>

<style scoped>
.perf-chart {
  width: 100%;
}
.perf-chart svg {
  width: 100%;
  height: 200px;
  display: block;
}
.line-portfolio {
  fill: none;
  stroke: #0f766e;
  stroke-width: 2.5;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.line-benchmark {
  fill: none;
  stroke: #9ca3af;
  stroke-width: 1.5;
  stroke-dasharray: 6 4;
  stroke-linecap: round;
}
.zero-line {
  stroke: rgba(15, 23, 42, 0.15);
  stroke-width: 1;
}
.perf-labels {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
  font-size: 12px;
  color: #64748b;
}
.perf-labels .legend {
  display: flex;
  align-items: center;
  gap: 12px;
  font-weight: 500;
  color: #0f172a;
}
.dot {
  display: inline-block;
  width: 8px;
  height: 3px;
  border-radius: 2px;
  margin-right: 4px;
}
.dot.portfolio {
  background: #0f766e;
}
.dot.benchmark {
  background: #9ca3af;
}
.empty-mini {
  padding: 40px 0;
  text-align: center;
  font-size: 13px;
  color: #64748b;
}
</style>
