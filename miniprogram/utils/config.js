const app = getApp();

function getBaseUrl() {
  return wx.getStorageSync("proana_base_url") || app.globalData.baseUrl || "http://127.0.0.1:8000";
}

module.exports = {
  getBaseUrl
};
