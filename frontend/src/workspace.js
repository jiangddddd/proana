import { reactive } from "vue";

const SELECTED_PORTFOLIO_KEY = "proana_selected_portfolio";

export function getSelectedPortfolioId() {
  return localStorage.getItem(SELECTED_PORTFOLIO_KEY) || "";
}

export function setSelectedPortfolioId(portfolioId) {
  if (!portfolioId) return;
  const current = localStorage.getItem(SELECTED_PORTFOLIO_KEY) || "";
  if (current === portfolioId) return;
  localStorage.setItem(SELECTED_PORTFOLIO_KEY, portfolioId);
  window.dispatchEvent(new Event("workspace:selection"));
}

export function clearSelectedPortfolioId() {
  const current = localStorage.getItem(SELECTED_PORTFOLIO_KEY) || "";
  if (!current) return;
  localStorage.removeItem(SELECTED_PORTFOLIO_KEY);
  window.dispatchEvent(new Event("workspace:selection"));
}

export function emitWorkspaceRefresh() {
  window.dispatchEvent(new Event("workspace:refresh"));
}

// 全局搜索状态
export const searchState = reactive({
  query: "",
});

export function setSearchQuery(query) {
  searchState.query = query;
}

export function clearSearchQuery() {
  searchState.query = "";
}
