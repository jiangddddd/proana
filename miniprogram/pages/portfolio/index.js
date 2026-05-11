const { ensureLogin } = require("../../utils/auth");
const { request } = require("../../utils/request");
const { money, signedMoney, percent } = require("../../utils/format");

const mockPortfolios = [
  { id: "mock-1", name: "长期核心组合", value: 326000, daily_pnl: 2300, daily_pct: 0.71, total_pnl: 38600, risk: 42, summary: "稳健增长，科技与宽基为主" },
  { id: "mock-2", name: "高弹性观察仓", value: 126800, daily_pnl: -420, daily_pct: -0.33, total_pnl: -1800, risk: 71, summary: "波动较高，适合小仓位跟踪" }
];

const mockDetail = {
  metrics: { total_market_value: 326000, daily_pnl: 2300, total_pnl: 38600, max_drawdown: -4.8, risk_score: 42 },
  holdings: [
    { id: "h1", symbol: "AAPL", name: "Apple", position_ratio: 28, total_pnl: 12600, total_return: 12.6 },
    { id: "h2", symbol: "QQQ", name: "纳指 ETF", position_ratio: 22, total_pnl: 8800, total_return: 8.2 },
    { id: "h3", symbol: "510300", name: "沪深300ETF", position_ratio: 18, total_pnl: -980, total_return: -1.4 }
  ],
  industry_distribution: [
    { label: "科技", ratio: 42 },
    { label: "宽基指数", ratio: 31 },
    { label: "消费", ratio: 14 }
  ]
};

Page({
  data: {
    selectedId: "",
    portfolios: [],
    detail: {},
    holdings: [],
    industries: []
  },

  onLoad() {
    if (!wx.getStorageSync("proana_preview") && !ensureLogin()) return;
    this.loadPage();
  },

  async loadPage() {
    try {
      const dashboard = wx.getStorageSync("proana_preview")
        ? { workspace_portfolios: mockPortfolios }
        : await request("/api/dashboard/summary");
      const portfolios = dashboard.workspace_portfolios || mockPortfolios;
      const selectedId = wx.getStorageSync("proana_selected_portfolio_id") || portfolios[0]?.id || "";
      this.setData({ portfolios, selectedId });
      await this.loadDetail(selectedId);
    } catch (error) {
      this.setData({ portfolios: mockPortfolios, selectedId: "mock-1" });
      this.setDetail(mockDetail);
    }
  },

  async loadDetail(id) {
    if (!id || wx.getStorageSync("proana_preview") || id.startsWith("mock")) {
      this.setDetail(mockDetail);
      return;
    }
    try {
      this.setDetail(await request(`/api/portfolios/${id}`));
    } catch (error) {
      this.setDetail(mockDetail);
    }
  },

  setDetail(data) {
    const metrics = data.metrics || {};
    const holdings = (data.holdings || []).map((item) => ({
      id: item.id,
      symbol: item.symbol,
      name: item.name,
      position: percent(item.position_ratio),
      pnl: signedMoney(item.total_pnl),
      returnText: percent(item.total_return),
      tone: Number(item.total_pnl || 0) >= 0 ? "positive" : "negative"
    }));
    const industries = (data.industry_distribution || []).map((item) => ({
      label: item.label,
      value: percent(item.ratio),
      width: Math.max(6, Number(item.ratio || 0))
    }));

    this.setData({
      detail: {
        totalValue: money(metrics.total_market_value),
        dailyPnl: signedMoney(metrics.daily_pnl),
        totalPnl: signedMoney(metrics.total_pnl),
        drawdown: percent(metrics.max_drawdown),
        riskScore: `${metrics.risk_score || 0}`,
        dailyTone: Number(metrics.daily_pnl || 0) >= 0 ? "positive" : "negative",
        totalTone: Number(metrics.total_pnl || 0) >= 0 ? "positive" : "negative"
      },
      holdings,
      industries
    });
  },

  selectPortfolio(event) {
    const id = event.currentTarget.dataset.id;
    wx.setStorageSync("proana_selected_portfolio_id", id);
    this.setData({ selectedId: id });
    this.loadDetail(id);
  },

  goHome() { wx.redirectTo({ url: "/pages/home/index" }); },
  goReport() { wx.redirectTo({ url: "/pages/report/index" }); },
  goRisk() { wx.redirectTo({ url: "/pages/risk/index" }); },
  goProfile() { wx.redirectTo({ url: "/pages/profile/index" }); }
});
