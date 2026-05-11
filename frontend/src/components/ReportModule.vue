<script setup>
defineProps({
  title: { type: String, required: true },
  content: { type: [String, Array], default: "" }
});
</script>

<template>
  <article class="report-module">
    <h3>{{ title }}</h3>
    <p v-if="typeof content === 'string'">{{ content }}</p>
    <ul v-else>
      <li v-for="item in content" :key="item">{{ item }}</li>
    </ul>
  </article>
</template>

