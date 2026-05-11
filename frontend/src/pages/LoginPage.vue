<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { authApi } from "../api";
import { setAuthSession } from "../auth";

const router = useRouter();
const mode = ref("login");
const loading = ref(false);
const error = ref("");

const form = reactive({
  mobile: "",
  password: "",
  nickname: ""
});

async function handleSubmit() {
  loading.value = true;
  error.value = "";
  try {
    const payload =
      mode.value === "register"
        ? await authApi.register({
            mobile: form.mobile,
            password: form.password,
            nickname: form.nickname || `用户${form.mobile.slice(-4)}`,
            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Shanghai"
          })
        : await authApi.login({
            mobile: form.mobile,
            password: form.password
          });
    setAuthSession(payload);
    router.push("/");
  } catch (err) {
    error.value = err.message || "登录失败";
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="login-layout">
    <section class="login-hero">
      <p class="page-eyebrow">ProAna ——个人投资者的智能资产管家</p>
      <h1>先登录，再进入你的组合工作台</h1>
      <p>第一版先把“用户自己的组合日报 + 账户体检”做顺，验证用户是否愿意录入组合、每天看日报。</p>
      <div class="pill-row">
        <span class="pill active">组合列表</span>
        <span class="pill">持仓录入</span>
        <span class="pill">AI 日报</span>
      </div>
    </section>

    <section class="login-panel">
      <div class="panel-header">
        <div>
          <h2>{{ mode === "login" ? "登录账户" : "创建账户" }}</h2>
          <p>注册成功后会直接签发 Bearer Token 并进入工作台。</p>
        </div>
      </div>

      <div class="pill-row">
        <button class="pill-button" :class="{ active: mode === 'login' }" type="button" @click="mode = 'login'">登录</button>
        <button class="pill-button" :class="{ active: mode === 'register' }" type="button" @click="mode = 'register'">注册</button>
      </div>

      <div v-if="error" class="inline-banner">{{ error }}</div>

      <div class="form-grid-modern compact">
        <label v-if="mode === 'register'" class="field">
          <span>昵称</span>
          <input v-model="form.nickname" type="text" placeholder="如：阿泽" />
        </label>
        <label class="field">
          <span>手机号</span>
          <input v-model="form.mobile" type="text" placeholder="13800138000" />
        </label>
        <label class="field">
          <span>密码</span>
          <input v-model="form.password" type="password" placeholder="至少 6 位" />
        </label>
      </div>

      <div class="card-button-row">
        <button class="primary-btn" type="button" :disabled="loading" @click="handleSubmit">
          {{ loading ? "提交中..." : mode === "login" ? "登录" : "注册并进入" }}
        </button>
      </div>
    </section>
  </div>
</template>
