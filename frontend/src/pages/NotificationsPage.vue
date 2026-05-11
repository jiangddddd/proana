<script setup>
import { computed, onMounted, ref } from "vue";

import { notificationApi } from "../api";
import EmptyState from "../components/EmptyState.vue";
import { formatRelativeTime } from "../utils/format";
import { emitWorkspaceRefresh } from "../workspace";

const loading = ref(true);
const error = ref("");
const items = ref([]);
const filter = ref("all");

const filteredItems = computed(() => {
  if (filter.value === "all") return items.value;
  if (filter.value === "unread") return items.value.filter((item) => !item.is_read);
  return items.value.filter((item) => item.category === filter.value);
});

async function loadNotifications() {
  loading.value = true;
  error.value = "";
  try {
    items.value = await notificationApi.list();
  } catch (err) {
    error.value = err.message || "加载提醒失败";
  } finally {
    loading.value = false;
  }
}

async function markRead(item) {
  if (item.is_read) return;
  try {
    await notificationApi.markRead(item.id);
    emitWorkspaceRefresh();
    await loadNotifications();
  } catch (err) {
    window.alert(err.message || "标记已读失败");
  }
}

async function markAllRead() {
  try {
    await notificationApi.markAllRead();
    emitWorkspaceRefresh();
    await loadNotifications();
  } catch (err) {
    window.alert(err.message || "全部已读失败");
  }
}

onMounted(loadNotifications);
</script>

<template>
  <div class="page-stack">
    <section class="page-hero">
      <div>
        <p class="page-eyebrow">Notifications</p>
        <h1>提醒中心</h1>
        <p>把日报、风险、事件和结构变化汇总在同一个入口，形成每天最值得看的变化流。</p>
      </div>
      <div class="hero-actions">
        <button class="ghost-btn" type="button" @click="markAllRead">全部标记已读</button>
      </div>
    </section>

    <div class="pill-row">
      <button class="pill-button" :class="{ active: filter === 'all' }" type="button" @click="filter = 'all'">全部</button>
      <button class="pill-button" :class="{ active: filter === 'unread' }" type="button" @click="filter = 'unread'">未读</button>
      <button class="pill-button" :class="{ active: filter === 'risk' }" type="button" @click="filter = 'risk'">风险</button>
      <button class="pill-button" :class="{ active: filter === 'report' }" type="button" @click="filter = 'report'">日报</button>
      <button class="pill-button" :class="{ active: filter === 'event' }" type="button" @click="filter = 'event'">事件</button>
    </div>

    <div v-if="error" class="inline-banner">{{ error }}</div>

    <div v-if="loading" class="workspace-placeholder">
      <h3>正在加载提醒消息流</h3>
      <p>站内提醒会先做轻量但高频可用。</p>
    </div>

    <section v-else class="panel">
      <div class="panel-header">
        <div>
          <h2>消息流</h2>
          <p>第一版先把站内提醒做顺，不急着接短信、微信或邮件。</p>
        </div>
      </div>

      <div v-if="filteredItems.length" class="message-stream">
        <article
          v-for="item in filteredItems"
          :key="item.id"
          class="message-card"
          :class="{ unread: !item.is_read }"
          @click="markRead(item)"
        >
          <div class="message-card-head">
            <div class="portfolio-card-title-row">
              <span class="soft-badge">{{ item.category }}</span>
              <small>{{ formatRelativeTime(item.created_at) }}</small>
            </div>
            <span v-if="!item.is_read" class="message-dot"></span>
          </div>
          <h3>{{ item.title }}</h3>
          <p>{{ item.body }}</p>
        </article>
      </div>
      <EmptyState
        v-else
        title="暂时没有新提醒"
        body="空状态也要告诉用户系统还在工作，比如哪些提醒规则已经开启、下一次日报何时会出现。"
      />
    </section>
  </div>
</template>
