<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { authApi, dashboardApi } from "./api";
import { authState, clearAuthSession } from "./auth";
import { getSelectedPortfolioId, setSelectedPortfolioId, searchState } from "./workspace";

const router = useRouter();
const route = useRoute();
const workspace = ref(null);
const workspaceLoading = ref(false);
const userMenuOpen = ref(false);

function toggleUserMenu() {
  userMenuOpen.value = !userMenuOpen.value;
}

function closeUserMenu() {
  userMenuOpen.value = false;
}

const userInitial = computed(() => {
  const name = authState.user?.nickname || authState.user?.mobile || "用户";
  return name.charAt(0).toUpperCase();
});

const isLoginPage = computed(() => route.name === "login");
const portfolioIdFromRoute = computed(() => String(route.params.portfolioId || ""));
const focusPortfolioId = computed(
  () => portfolioIdFromRoute.value || getSelectedPortfolioId() || workspace.value?.selected_portfolio_id || ""
);
const focusPortfolio = computed(() => {
  if (!workspace.value?.workspace_portfolios?.length) return null;
  return (
    workspace.value.workspace_portfolios.find((item) => item.id === focusPortfolioId.value) ||
    workspace.value.selected_portfolio ||
    workspace.value.workspace_portfolios[0]
  );
});
const unreadCount = computed(
  () => workspace.value?.notifications?.filter((item) => !item.is_read).length || 0
);

const navItems = computed(() => {
  const portfolioId = focusPortfolio.value?.id;
  return [
    { key: "dashboard", label: "总览", route: { name: "dashboard" } },
    { key: "detail", label: "组合详情", route: portfolioId ? { name: "portfolio-detail", params: { portfolioId } } : { name: "portfolio-create" } },
    { key: "report", label: "日报", route: portfolioId ? { name: "portfolio-report", params: { portfolioId } } : { name: "portfolio-create" } },
    { key: "history", label: "历史日报", route: portfolioId ? { name: "history", params: { portfolioId } } : { name: "portfolio-create" } },
    { key: "risk", label: "风险中心", route: portfolioId ? { name: "risk-center", params: { portfolioId } } : { name: "portfolio-create" } },
    { key: "notifications", label: "提醒中心", route: { name: "notifications" } },
    { key: "about", label: "关于我们", route: { name: "about" } }
  ];
});

function activeNavKey(item) {
  const routeName = String(route.name || "");
  if (item.key === "detail") return routeName === "portfolio-detail";
  if (item.key === "report") return routeName === "portfolio-report";
  if (item.key === "history") return routeName === "history";
  if (item.key === "risk") return routeName === "risk-center";
  if (item.key === "notifications") return routeName === "notifications";
  if (item.key === "settings") return routeName === "settings";
  if (item.key === "crypto") return routeName === "crypto-portfolio";
  if (item.key === "about") return routeName === "about";
  if (item.key === "create") return routeName === "portfolio-create";
  return routeName === "dashboard";
}

async function loadWorkspace() {
  if (isLoginPage.value || !authState.token) return;
  workspaceLoading.value = true;
  try {
    const summary = await dashboardApi.summary(focusPortfolioId.value);
    workspace.value = summary;
    if (summary.selected_portfolio_id) {
      setSelectedPortfolioId(summary.selected_portfolio_id);
    }
  } catch (error) {
    workspace.value = null;
  } finally {
    workspaceLoading.value = false;
  }
}

async function handleLogout() {
  try {
    await authApi.logout();
  } catch (error) {
    // Ignore remote logout failure and still clear the local session.
  }
  clearAuthSession();
  router.push("/login");
}

function handleWorkspaceEvent() {
  loadWorkspace();
}

onMounted(() => {
  window.addEventListener("workspace:refresh", handleWorkspaceEvent);
  window.addEventListener("workspace:selection", handleWorkspaceEvent);
  loadWorkspace();
});

onBeforeUnmount(() => {
  window.removeEventListener("workspace:refresh", handleWorkspaceEvent);
  window.removeEventListener("workspace:selection", handleWorkspaceEvent);
});

watch(
  () => route.fullPath,
  () => {
    loadWorkspace();
  }
);
</script>

<template>
  <router-view v-if="isLoginPage" />

  <div v-else class="workspace-shell">
    <aside class="workspace-sidebar">
      <div class="brand-block">
        <div class="brand-mark">AI</div>
        <div>
          <p class="brand-title">ProAna</p>
          <p class="brand-caption">个人投资者的智能资产管家</p>
        </div>
      </div>

      <nav class="sidebar-nav">
        <button
          v-for="item in navItems"
          :key="item.key"
          class="sidebar-link"
          :class="{ active: activeNavKey(item) }"
          type="button"
          @click="router.push(item.route)"
        >
          <span>{{ item.label }}</span>
        </button>
      </nav>

      <div v-if="focusPortfolio" class="focus-card">
        <p class="focus-eyebrow">当前聚焦</p>
        <h3>{{ focusPortfolio.name }}</h3>
        <p>{{ focusPortfolio.one_line }}</p>
      </div>

      <div v-if="focusPortfolio" class="risk-score-card">
        <div class="risk-row">
          <span>风险评分</span>
          <strong>{{ focusPortfolio.risk }} / 100</strong>
        </div>
        <div class="risk-track">
          <div class="risk-track-fill" :style="{ width: `${focusPortfolio.risk}%` }"></div>
        </div>
        <p>{{ focusPortfolio.risk_label }}</p>
      </div>

      <div class="sidebar-user">
        <div>
          <strong>{{ authState.user?.nickname || "用户" }}</strong>
          <p>{{ focusPortfolio?.tag || "组合工作台" }}</p>
        </div>
        <button class="ghost-btn" type="button" @click="handleLogout">退出</button>
      </div>
    </aside>

    <div class="workspace-main">
      <header class="workspace-topbar">
        <div class="mobile-nav">
          <button
            v-for="item in navItems"
            :key="`mobile-${item.key}`"
            class="mobile-nav-btn"
            :class="{ active: activeNavKey(item) }"
            type="button"
            @click="router.push(item.route)"
          >
            {{ item.label }}
          </button>
        </div>

        <div class="topbar-actions">
          <button class="icon-btn" type="button" @click="router.push({ name: 'notifications' })">
            提醒
            <span v-if="unreadCount" class="badge-dot">{{ unreadCount }}</span>
          </button>
          <div class="user-menu">
            <button
              class="user-avatar"
              type="button"
              @click="toggleUserMenu"
              :title="authState.user?.nickname || '我的账户'"
            >
              {{ userInitial }}
            </button>
            <div v-if="userMenuOpen" class="user-dropdown">
              <div class="user-dropdown-info">
                <strong>{{ authState.user?.nickname || "用户" }}</strong>
                <p>{{ authState.user?.mobile || "" }}</p>
              </div>
              <div class="user-dropdown-divider" />
              <button class="user-dropdown-item" type="button" @click="handleLogout">
                <span>退出登录</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      <div v-if="workspaceLoading && !workspace" class="workspace-placeholder">
        <h3>正在准备工作台</h3>
        <p>组合、日报和提醒会一起同步进来。</p>
      </div>

      <main v-else class="workspace-content">
        <router-view />
      </main>
    </div>
  </div>
</template>
