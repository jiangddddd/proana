<script setup>
defineProps({
  title: { type: String, required: true },
  value: { type: String, required: true },
  subtitle: { type: String, default: "" },
  tone: { type: String, default: "" },
  details: { type: Array, default: () => [] }
});
</script>

<template>
  <article class="metric-card" :class="tone">
    <p class="eyebrow">{{ title }}</p>
    <h3>{{ value }}</h3>
    <p v-if="subtitle" class="metric-subtitle">{{ subtitle }}</p>
    <div v-if="details.length" class="metric-detail-rows">
      <div v-for="row in details" :key="row.label" class="metric-detail-row" :class="row.tone || ''">
        <span>{{ row.label }}</span>
        <strong>{{ row.value }}</strong>
      </div>
    </div>
  </article>
</template>

