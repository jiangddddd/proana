const { request } = require("./request");

function wxLoginCode() {
  return new Promise((resolve, reject) => {
    wx.login({
      success(res) {
        if (res.code) {
          resolve(res.code);
          return;
        }
        reject(new Error("微信登录 code 获取失败"));
      },
      fail(err) {
        reject(new Error(err.errMsg || "微信登录失败"));
      }
    });
  });
}

async function loginWithWechat(profile = {}) {
  const code = await wxLoginCode();
  const payload = await request("/api/auth/wechat/login", {
    method: "POST",
    data: {
      code,
      nickname: profile.nickName || profile.nickname || "",
      avatar_url: profile.avatarUrl || profile.avatar_url || ""
    }
  });

  wx.setStorageSync("proana_token", payload.token);
  wx.setStorageSync("proana_user", payload.user);
  getApp().globalData.user = payload.user;
  return payload;
}

function ensureLogin() {
  const token = wx.getStorageSync("proana_token");
  if (!token) {
    wx.redirectTo({ url: "/pages/login/index" });
    return false;
  }
  return true;
}

function logout() {
  wx.removeStorageSync("proana_token");
  wx.removeStorageSync("proana_user");
  getApp().globalData.user = null;
  wx.redirectTo({ url: "/pages/login/index" });
}

module.exports = {
  ensureLogin,
  loginWithWechat,
  logout
};
