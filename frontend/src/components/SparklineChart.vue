<script setup>
import { computed } from "vue";

import { formatCurrency } from "../utils/format";

const props = defineProps({
  points: { type: Array, default: () => [] },
  height: { type: Number, default: 180 },
  valueFormatter: {
    type: Function,
    default: (value) => formatCurrency(value)
  }
});

const path = computed(() => {
  if (!props.points.length) return "";
  const width = 600;
  const values = props.points.map((point) => point.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;

  return props.points
    .map((point, index) => {
      const x = props.points.length === 1 ? width / 2 : (index / (props.points.length - 1)) * width;
      const y = props.height - ((point.value - min) / range) * (props.height - 32) - 16;
      return `${index === 0 ? "M" : "L"} ${x} ${y}`;
    })
    .join(" ");
});
</script>

<template>
  <div class="sparkline">
    <svg v-if="points.length" viewBox="0 0 600 180" preserveAspectRatio="none">
      <path :d="path" />
    </svg>
    <div v-else class="empty-mini">生成首篇日报后会出现收益曲线。</div>
    <div v-if="points.length" class="sparkline-labels">
      <span>{{ points[0]?.date }}</span>
      <span>{{ valueFormatter(points[points.length - 1]?.value) }}</span>
    </div>
  </div>
</template>
