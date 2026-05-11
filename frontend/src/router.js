import { createRouter, createWebHistory } from "vue-router";

import { isAuthenticated } from "./auth";
import CreatePortfolioPage from "./pages/CreatePortfolioPage.vue";
import DashboardPage from "./pages/DashboardPage.vue";
import HistoryPage from "./pages/HistoryPage.vue";
import HoldingFormPage from "./pages/HoldingFormPage.vue";
import LoginPage from "./pages/LoginPage.vue";
import NotificationsPage from "./pages/NotificationsPage.vue";
import PortfolioDetailPage from "./pages/PortfolioDetailPage.vue";
import AboutPage from "./pages/AboutPage.vue";
import CryptoPortfolioPage from "./pages/CryptoPortfolioPage.vue";
import ReportDetailPage from "./pages/ReportDetailPage.vue";
import RiskCenterPage from "./pages/RiskCenterPage.vue";
import SettingsPage from "./pages/SettingsPage.vue";

const routes = [
  { path: "/login", name: "login", component: LoginPage, meta: { public: true } },
  { path: "/", name: "dashboard", component: DashboardPage },
  { path: "/create", name: "portfolio-create", component: CreatePortfolioPage },
  { path: "/portfolios/:portfolioId", name: "portfolio-detail", component: PortfolioDetailPage, props: true },
  {
    path: "/portfolios/:portfolioId/report/:reportId?",
    name: "portfolio-report",
    component: ReportDetailPage,
    props: true
  },
  { path: "/portfolios/:portfolioId/history", name: "history", component: HistoryPage, props: true },
  { path: "/portfolios/:portfolioId/risk", name: "risk-center", component: RiskCenterPage, props: true },
  { path: "/notifications", name: "notifications", component: NotificationsPage },
  { path: "/portfolio/crypto", name: "crypto-portfolio", component: CryptoPortfolioPage },
  { path: "/settings", name: "settings", component: SettingsPage },
  { path: "/about", name: "about", component: AboutPage },
  { path: "/portfolios/:portfolioId/holdings/new", name: "holding-create", component: HoldingFormPage, props: true },
  { path: "/holdings/:holdingId/edit", name: "holding-edit", component: HoldingFormPage, props: true }
];

const router = createRouter({
  history: createWebHistory("/proana/"),
  routes,
  scrollBehavior() {
    return { top: 0 };
  }
});

router.beforeEach((to) => {
  if (to.meta.public && isAuthenticated()) {
    return { name: "dashboard" };
  }
  if (!to.meta.public && !isAuthenticated()) {
    return { name: "login" };
  }
  return true;
});

export default router;
