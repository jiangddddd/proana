const { ensureLogin, logout } = require("../../utils/auth");

Page({
  data: {
    user: {},
    avatarText: "PA",
    settings: [
      { label: "日报风格", desc: "先结论后依据，专业克制", value: "默认" },
      { label: "提醒级别", desc: "只提醒高优先级风险", value: "高优先级" },
      { label: "默认语言", desc: "日报和提醒使用中文", value: "中文" }
    ]
  },

  onLoad() {
    if (!wx.getStorageSync("proana_preview") && !ensureLogin()) return;
    const user = wx.getStorageSync("proana_user") || { nickname: "ProAna 用户" };
    const nickname = user.nickname || "ProAna 用户";
    this.setData({
      user,
      avatarText: nickname.slice(0, 2).toUpperCase()
    });
  },

  handleLogout() {
    wx.removeStorageSync("proana_preview");
    logout();
  },

  goHome() { wx.redirectTo({ url: "/pages/home/index" }); },
  goPortfolio() { wx.redirectTo({ url: "/pages/portfolio/index" }); },
  goReport() { wx.redirectTo({ url: "/pages/report/index" }); },
  goRisk() { wx.redirectTo({ url: "/pages/risk/index" }); }
});
