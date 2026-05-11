App({
  globalData: {
    baseUrl: "http://127.0.0.1:8000",
    user: null
  },

  onLaunch() {
    const user = wx.getStorageSync("proana_user");
    if (user) {
      this.globalData.user = user;
    }
  }
});
