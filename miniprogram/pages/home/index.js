const { ensureLogin } = require("../../utils/auth");
const { request } = require("../../utils/request");
const { money, signedMoney, percent } = require("../../utils/format");

const mockDashboard = {
  total_assets: 528600,
  daily_pnl: 2860,
  total_pnl: 42800,
  average_risk_score: 48,
  total_holdings: 18,
  selected_portfolio: {
    one_line: "今日收益主要来自核心科技仓位，组合风险仍在可控区间。",
    watch_items: [{ title: "关注最大行业暴露", desc: "科技仓位较高，明日优先看回撤变化。" }]
  },
  workspace_portfolios: [
    { id: "mock-1", name: "长期核心组合", value: 326000, daily_pnl: 2300, daily_pct: 0.71, total_pnl: 38600, risk: 42, summary: "稳健增长，科技与宽基为主" },
    { id: "mock-2", name: "高弹性观察仓", value: 126800, daily_pnl: -420, daily_pct: -0.33, total_pnl: -1800, risk: 71, summary: "波动较高，适合小仓位跟踪" }
  ]
};

Page({
  data: {
    summary: {},
    portfolios: []
  },

  onLoad() {
    if (!wx.getStorageSync("proana_preview") && !ensureLogin()) return;
    this.loadDashboard();
  },

  async loadDashboard() {
    try {
      const data = wx.getStorageSync("proana_preview")
        ? mockDashboard
        : await request("/api/dashboard/summary");
      this.setDashboard(data);
    } catch (error) {
      this.setDashboard(mockDashboard);
      wx.showToast({ title: "已显示预览数据", icon: "none" });
    }
  },

  setDashboard(data) {
    const selected = data.selected_portfolio || {};
    const watch = selected.watch_items && selected.watch_items[0];
    const portfolios = (data.workspace_portfolios || []).map((item, index) => ({
      id: item.id,
      name: item.name,
      summary: item.summary || "组合结构等待进一步分析",
      risk: item.risk || 0,
      valueText: money(item.value),
      dailyText: `${signedMoney(item.daily_pnl)} / ${percent(item.daily_pct)}`,
      dailyTone: Number(item.daily_pnl || 0) >= 0 ? "positive" : "negative",
      bars: index % 2 === 0 ? [36, 52, 42, 68, 86] : [72, 46, 58, 34, 42]
    }));

    this.setData({
      summary: {
        totalAssets: money(data.total_assets),
        dailyPnl: signedMoney(data.daily_pnl),
        dailyTone: Number(data.daily_pnl || 0) >= 0 ? "positive" : "negative",
        totalPnl: signedMoney(data.total_pnl),
        totalTone: Number(data.total_pnl || 0) >= 0 ? "positive" : "negative",
        riskScore: `${Math.round(data.average_risk_score || 0)} / 100`,
        holdings: data.total_holdings || 0,
        oneLine: selected.one_line || "生成第一篇日报后，ProAna 会给出今日资产管家建议。",
        watchText: watch ? `${watch.title}：${watch.desc}` : "先录入组合和持仓，系统会逐步沉淀资产快照。"
      },
      portfolios
    });
  },

  openPortfolio(event) {
    wx.setStorageSync("proana_selected_portfolio_id", event.currentTarget.dataset.id);
    wx.redirectTo({ url: "/pages/portfolio/index" });
  },

  goPortfolio() { wx.redirectTo({ url: "/pages/portfolio/index" }); },
  goReport() { wx.redirectTo({ url: "/pages/report/index" }); },
  goRisk() { wx.redirectTo({ url: "/pages/risk/index" }); },
  goProfile() { wx.redirectTo({ url: "/pages/profile/index" }); }
});
