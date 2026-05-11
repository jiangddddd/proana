import { clearAuthSession, getAuthToken } from "./auth";

const API_PREFIX = import.meta.env.PROD ? "/proana" : "";

async function request(path, options = {}) {
  const token = getAuthToken();
  const url = path.startsWith("/api/") || path.startsWith("/portfolio/") ? `${API_PREFIX}${path}` : path;
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {})
    },
    ...options
  });

  if (response.status === 204) {
    return null;
  }

  const data = await response.json();
  if (!response.ok) {
    if (response.status === 401) {
      clearAuthSession();
      const loginPath = `${API_PREFIX}/login`;
      if (window.location.pathname !== loginPath) {
        window.location.href = loginPath;
      }
    }
    throw new Error(data.detail || "请求失败");
  }
  return data;
}

export const authApi = {
  register: (payload) => request("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) => request("/api/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: () => request("/api/auth/me"),
  logout: () => request("/api/auth/logout", { method: "POST" })
};

export const dashboardApi = {
  summary: (selectedPortfolioId = "") =>
    request(
      selectedPortfolioId
        ? `/api/dashboard/summary?selected_portfolio_id=${encodeURIComponent(selectedPortfolioId)}`
        : "/api/dashboard/summary"
    )
};

export const portfolioApi = {
  list: () => request("/api/portfolios"),
  create: (payload) => request("/api/portfolios", { method: "POST", body: JSON.stringify(payload) }),
  detail: (portfolioId) => request(`/api/portfolios/${portfolioId}`),
  update: (portfolioId, payload) =>
    request(`/api/portfolios/${portfolioId}`, { method: "PUT", body: JSON.stringify(payload) }),
  remove: (portfolioId) => request(`/api/portfolios/${portfolioId}`, { method: "DELETE" }),
  tradeCalendar: (portfolioId, year, month) => {
    const params = new URLSearchParams();
    if (year) params.append("year", String(year));
    if (month) params.append("month", String(month));
    const query = params.toString();
    return request(`/api/portfolios/${portfolioId}/trade-calendar${query ? `?${query}` : ""}`);
  }
};

export const holdingApi = {
  searchInstruments: (market, query, limit = 8) =>
    request(
      `/api/holdings/instrument-search?market=${encodeURIComponent(market)}&query=${encodeURIComponent(query)}&limit=${encodeURIComponent(limit)}`
    ),
  create: (payload) => request("/api/holdings", { method: "POST", body: JSON.stringify(payload) }),
  detail: (holdingId) => request(`/api/holdings/${holdingId}`),
  update: (holdingId, payload) => request(`/api/holdings/${holdingId}`, { method: "PUT", body: JSON.stringify(payload) }),
  remove: (holdingId) => request(`/api/holdings/${holdingId}`, { method: "DELETE" })
};

export const reportApi = {
  generate: (portfolioId) => request(`/api/reports/generate/${portfolioId}`, { method: "POST" }),
  list: (portfolioId) => request(`/api/reports/${portfolioId}`),
  detail: (reportId) => request(`/api/reports/detail/${reportId}`),
  history: (portfolioId) => request(`/api/reports/history/${portfolioId}`)
};

export const notificationApi = {
  list: () => request("/api/notifications"),
  markRead: (notificationId) => request(`/api/notifications/${notificationId}/read`, { method: "POST" }),
  markAllRead: () => request("/api/notifications/read-all", { method: "POST" })
};

export const settingsApi = {
  detail: () => request("/api/settings"),
  update: (payload) => request("/api/settings", { method: "PUT", body: JSON.stringify(payload) })
};

export const cryptoApi = {
  searchAssets: (keyword, limit = 20) =>
    request(`/api/crypto/assets/search?keyword=${encodeURIComponent(keyword)}&limit=${limit}`),
  syncAssets: () => request("/api/crypto/assets/sync", { method: "POST" }),
  syncMarkets: () => request("/api/crypto/markets/sync", { method: "POST" }),
  getQuotes: (ids) => request(`/api/crypto/quotes?ids=${encodeURIComponent(ids)}`),
  listHoldings: () => request("/api/portfolio/crypto-holdings"),
  createHolding: (payload) => request("/api/portfolio/crypto-holdings", { method: "POST", body: JSON.stringify(payload) }),
  updateHolding: (id, payload) => request(`/api/portfolio/crypto-holdings/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteHolding: (id) => request(`/api/portfolio/crypto-holdings/${id}`, { method: "DELETE" })
};
