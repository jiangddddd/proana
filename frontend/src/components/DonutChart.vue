<script setup>
import { computed } from "vue";

import { formatNumber, formatPercent } from "../utils/format";

const props = defineProps({
  title: { type: String, required: true },
  items: { type: Array, default: () => [] }
});

const palette = ["#0f766e", "#f59e0b", "#0f172a", "#dc2626", "#3b82f6", "#65a30d"];

const gradient = computed(() => {
  if (!props.items.length) return "#d4d4d8";
  let start = 0;
  const stops = props.items.slice(0, 6).map((item, index) => {
    const size = item.ratio * 360;
    const end = start + size;
    const color = palette[index % palette.length];
    const stop = `${color} ${start}deg ${end}deg`;
    start = end;
    return stop;
  });
  return `conic-gradient(${stops.join(", ")})`;
});
</script>

<template>
  <div class="donut-card">
    <div class="donut-visual" :style="{ background: gradient }">
      <div class="donut-hole">{{ title }}</div>
    </div>
    <ul class="legend-list">
      <li v-for="(item, index) in items.slice(0, 6)" :key="item.label">
        <span class="legend-dot" :style="{ backgroundColor: palette[index % palette.length] }"></span>
        <div>
          <strong>{{ item.label }}</strong>
          <small>{{ formatPercent(item.ratio) }} · {{ formatNumber(item.value) }}</small>
        </div>
      </li>
    </ul>
  </div>
</template>

