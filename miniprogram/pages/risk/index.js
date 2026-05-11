const { ensureLogin } = require("../../utils/auth");
const { request } = require("../../utils/request");

const mockRisk = {
  metrics: { risk_score: 48, risk_label: "中性" },
  risk_modules: [
    { title: "集中度风险", score: 46, desc: "第一大持仓占比可控。", action: "继续观察前 3 大持仓权重变化。" },
    { title: "主题暴露", score: 62, desc: "科技主题略高。", action: "如果连续回撤，优先降低高波动仓位。" },
    { title: "回撤承受力", score: 38, desc: "阶段回撤仍在舒适区间。", action: "保持组合层复盘，不因单日波动调整。" }
  ],
  risk_events: [
    { id: "e1", event_type: "日报提醒", title: "行业暴露变化", content: "最大行业暴露接近观察线，建议明日继续跟踪。" }
  ]
};

Page({
  data: {
    score: "0 / 100",
    scoreLabel: "待分析",
    modules: [],
    events: []
  },

  onLoad() {
    if (!wx.getStorageSync("proana_preview") && !ensureLogin()) return;
    this.loadRisk();
  },

  async loadRisk() {
    try {
      if (wx.getStorageSync("proana_preview")) {
        this.setRisk(mockRisk);
        return;
      }
      const portfolioId = wx.getStorageSync("proana_selected_portfolio_id");
      this.setRisk(await request(`/api/portfolios/${portfolioId}`));
    } catch (error) {
      this.setRisk(mockRisk);
    }
  },

  setRisk(data) {
    const metrics = data.metrics || {};
    this.setData({
      score: `${metrics.risk_score || 0} / 100`,
      scoreLabel: metrics.risk_label || "待分析",
      modules: data.risk_modules || [],
      events: (data.risk_events || []).map((item) => ({
        id: item.id,
        type: item.event_type,
        title: item.title,
        content: item.content
      }))
    });
  },

  goHome() { wx.redirectTo({ url: "/pages/home/index" }); },
  goPortfolio() { wx.redirectTo({ url: "/pages/portfolio/index" }); },
  goReport() { wx.redirectTo({ url: "/pages/report/index" }); },
  goProfile() { wx.redirectTo({ url: "/pages/profile/index" }); }
});
