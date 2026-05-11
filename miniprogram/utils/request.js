const { getBaseUrl } = require("./config");

function request(path, options = {}) {
  const token = wx.getStorageSync("proana_token");
  const headers = Object.assign(
    {
      "Content-Type": "application/json"
    },
    options.header || {}
  );
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  return new Promise((resolve, reject) => {
    wx.request({
      url: `${getBaseUrl()}${path}`,
      method: options.method || "GET",
      data: options.data || {},
      header: headers,
      timeout: options.timeout || 12000,
      success(res) {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
          return;
        }
        const detail = res.data && (res.data.detail || res.data.message);
        reject(new Error(detail || `请求失败：${res.statusCode}`));
      },
      fail(err) {
        reject(new Error(err.errMsg || "网络请求失败"));
      }
    });
  });
}

module.exports = {
  request
};
