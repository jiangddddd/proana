const { loginWithWechat } = require("../../utils/auth");

Page({
  data: {
    baseUrl: "",
    loading: false,
    error: ""
  },

  onLoad() {
    const app = getApp();
    this.setData({
      baseUrl: wx.getStorageSync("proana_base_url") || app.globalData.baseUrl
    });
  },

  onBaseUrlInput(event) {
    this.setData({ baseUrl: event.detail.value });
    wx.setStorageSync("proana_base_url", event.detail.value);
  },

  async handleWechatLogin() {
    this.setData({ loading: true, error: "" });
    try {
      const profile = await this.getProfile();
      await loginWithWechat(profile);
      wx.redirectTo({ url: "/pages/home/index" });
    } catch (error) {
      this.setData({ error: error.message || "登录失败，请稍后重试" });
    } finally {
      this.setData({ loading: false });
    }
  },

  getProfile() {
    return new Promise((resolve) => {
      if (!wx.getUserProfile) {
        resolve({});
        return;
      }
      wx.getUserProfile({
        desc: "用于展示 ProAna 用户头像与昵称",
        success: (res) => resolve(res.userInfo || {}),
        fail: () => resolve({})
      });
    });
  },

  enterPreview() {
    wx.setStorageSync("proana_preview", true);
    wx.redirectTo({ url: "/pages/home/index" });
  }
});
