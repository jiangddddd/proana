<script setup>
import { onMounted, reactive, ref } from "vue";

import { settingsApi } from "../api";

const loading = ref(true);
const saving = ref(false);
const error = ref("");
const settings = ref(null);

const form = reactive({
  report_style: "",
  report_schedule: "",
  report_focus: "",
  notification_inbox_enabled: true,
  notification_risk_level: "",
  notification_digest_enabled: true,
  default_benchmarks: "",
  default_risk_profile: "",
  default_language: ""
});

function syncForm(payload) {
  settings.value = payload;
  form.report_style = payload.report_style;
  form.report_schedule = payload.report_schedule;
  form.report_focus = (payload.report_focus || []).join(" / ");
  form.notification_inbox_enabled = payload.notification_inbox_enabled;
  form.notification_risk_level = payload.notification_risk_level;
  form.notification_digest_enabled = payload.notification_digest_enabled;
  form.default_benchmarks = payload.default_benchmarks;
  form.default_risk_profile = payload.default_risk_profile;
  form.default_language = payload.default_language;
}

async function loadSettings() {
  loading.value = true;
  error.value = "";
  try {
    syncForm(await settingsApi.detail());
  } catch (err) {
    error.value = err.message || "加载设置失败";
  } finally {
    loading.value = false;
  }
}

async function saveSettings() {
  saving.value = true;
  error.value = "";
  try {
    const payload = await settingsApi.update({
      report_style: form.report_style,
      report_schedule: form.report_schedule,
      report_focus: form.report_focus.split("/").map((item) => item.trim()).filter(Boolean),
      notification_inbox_enabled: form.notification_inbox_enabled,
      notification_risk_level: form.notification_risk_level,
      notification_digest_enabled: form.notification_digest_enabled,
      default_benchmarks: form.default_benchmarks,
      default_risk_profile: form.default_risk_profile,
      default_language: form.default_language
    });
    syncForm(payload);
  } catch (err) {
    error.value = err.message || "保存设置失败";
  } finally {
    saving.value = false;
  }
}

function resetForm() {
  if (settings.value) syncForm(settings.value);
}

onMounted(loadSettings);
</script>

<template>
  <div class="page-stack">
    <section class="page-hero">
      <div>
        <p class="page-eyebrow">Preferences</p>
        <h1>产品设置</h1>
        <p>这里决定日报怎么写、提醒何时来、组合默认怎么创建。</p>
      </div>
      <div class="hero-actions">
        <button class="ghost-btn" type="button" @click="resetForm">恢复显示值</button>
        <button class="primary-btn" type="button" :disabled="saving" @click="saveSettings">
          {{ saving ? "保存中..." : "保存设置" }}
        </button>
      </div>
    </section>

    <div v-if="error" class="inline-banner">{{ error }}</div>

    <div v-if="loading" class="workspace-placeholder">
      <h3>正在同步产品设置</h3>
      <p>日报偏好、通知偏好和组合默认项会一起载入。</p>
    </div>

    <div v-else class="content-grid content-grid--create">
      <section class="panel">
        <div class="panel-header">
          <div>
            <h2>当前状态</h2>
            <p>用产品语言把设置讲清楚，而不是做成技术配置页。</p>
          </div>
        </div>

        <div class="insight-list">
          <article class="insight-item">
            <span>默认 AI 风格</span>
            <strong>{{ form.report_style }}</strong>
          </article>
          <article class="insight-item">
            <span>日报生成时间</span>
            <strong>{{ form.report_schedule }}</strong>
          </article>
          <article class="insight-item">
            <span>高优先级提醒</span>
            <strong>{{ settings?.high_priority_rules }}</strong>
          </article>
        </div>
      </section>

      <div class="side-panel-stack">
        <section class="panel">
          <div class="panel-header">
            <div>
              <h2>日报偏好</h2>
              <p>控制日报的语气、节奏和重点。</p>
            </div>
          </div>
          <div class="form-grid-modern compact">
            <label class="field">
              <span>输出风格</span>
              <input v-model="form.report_style" type="text" />
            </label>
            <label class="field">
              <span>默认节奏</span>
              <input v-model="form.report_schedule" type="text" />
            </label>
            <label class="field">
              <span>重点关注</span>
              <input v-model="form.report_focus" type="text" placeholder="用 / 分隔多个关注项" />
            </label>
          </div>
        </section>

        <section class="panel">
          <div class="panel-header">
            <div>
              <h2>通知偏好</h2>
              <p>第一版先把站内提醒做扎实。</p>
            </div>
          </div>
          <div class="form-grid-modern compact">
            <label class="field">
              <span>站内提醒</span>
              <select v-model="form.notification_inbox_enabled">
                <option :value="true">已开启</option>
                <option :value="false">已关闭</option>
              </select>
            </label>
            <label class="field">
              <span>高风险预警</span>
              <input v-model="form.notification_risk_level" type="text" />
            </label>
            <label class="field">
              <span>日报推送摘要</span>
              <select v-model="form.notification_digest_enabled">
                <option :value="true">已开启</option>
                <option :value="false">已关闭</option>
              </select>
            </label>
          </div>
        </section>

        <section class="panel">
          <div class="panel-header">
            <div>
              <h2>组合默认项</h2>
              <p>新建组合时尽量减少重复输入。</p>
            </div>
          </div>
          <div class="form-grid-modern compact">
            <label class="field">
              <span>默认基准</span>
              <input v-model="form.default_benchmarks" type="text" />
            </label>
            <label class="field">
              <span>默认风险画像</span>
              <input v-model="form.default_risk_profile" type="text" />
            </label>
            <label class="field">
              <span>默认报告语言</span>
              <input v-model="form.default_language" type="text" />
            </label>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
