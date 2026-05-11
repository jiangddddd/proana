const { ensureLogin } = require("../../utils/auth");
const { request } = require("../../utils/request");

const mockReport = {
  report_date: "2026-05-11",
  headline: "今日组合表现偏稳，主要收益来自核心仓位，风险评分维持中性。",
  conclusion: "账户整体处于可观察区间，短期不需要因为单日波动改变组合结构。",
  attribution: ["主要贡献来自科技与宽基 ETF，拖累来自高波动观察仓。"],
  structure_check: ["第一大行业暴露略高，组合仍需要关注科技仓位集中。"],
  risk_alerts: ["如果明日继续回撤，建议优先观察高波动仓位变化。"],
  tomorrow_focus: ["关注核心组合回撤与最大行业暴露变化。"],
  one_line_suggestion: "保持组合层视角，先看风险变化，再看单票表现。"
};

Page({
  data: {
    report: {},
    sections: []
  },

  onLoad() {
    if (!wx.getStorageSync("proana_preview") && !ensureLogin()) return;
    this.loadReport();
  },

  async loadReport() {
    try {
      if (wx.getStorageSync("proana_preview")) {
        this.setReport(mockReport);
        return;
      }
      const portfolioId = wx.getStorageSync("proana_selected_portfolio_id");
      const list = await request(`/api/reports/${portfolioId}`);
      const latest = list && list[0];
      this.setReport(latest ? await request(`/api/reports/detail/${latest.id}`) : mockReport);
    } catch (error) {
      this.setReport(mockReport);
    }
  },

  setReport(data) {
    this.setData({
      report: {
        date: data.report_date || "今日",
        headline: data.headline || "还没有生成日报",
        oneLine: data.one_line_suggestion || "生成日报后，这里会展示 ProAna 的一句话建议。"
      },
      sections: [
        { title: "今日结论", content: data.conclusion || "" },
        { title: "收益归因", content: (data.attribution || []).join(" ") },
        { title: "结构体检", content: (data.structure_check || []).join(" ") },
        { title: "风险提醒", content: (data.risk_alerts || []).join(" ") },
        { title: "明日关注", content: (data.tomorrow_focus || []).join(" ") }
      ].filter((item) => item.content)
    });
  },

  goHome() { wx.redirectTo({ url: "/pages/home/index" }); },
  goPortfolio() { wx.redirectTo({ url: "/pages/portfolio/index" }); },
  goRisk() { wx.redirectTo({ url: "/pages/risk/index" }); },
  goProfile() { wx.redirectTo({ url: "/pages/profile/index" }); }
});
