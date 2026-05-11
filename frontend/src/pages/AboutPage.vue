<script setup>
</script>

<template>
  <div class="about-page">
    <header class="about-header">
      <h1>关于我们</h1>
      <p class="about-subhead">项目初衷与联系方式</p>
    </header>

    <section class="about-section">
      <h2>项目初衷</h2>
      <p class="about-lead">
        这个项目诞生于对“高效、清晰的投资管理”的追求。我们希望为个人投资者和中小机构打造一款轻量、智能的组合管理工具，让每日持仓跟踪、风险监测和组合日报不再依赖繁琐的表格与人工统计。
      </p>
      <p class="about-body">
        核心目标很简单：把分散在不同市场（A 股、港股、美股、基金）的持仓数据统一起来，用自动化的方式生成每日快照和日报，帮助用户用更少的时间做出更好的投资决策。
      </p>
    </section>

    <section class="about-section">
      <h2>欢迎反馈</h2>
      <p class="about-lead">
        如果你在使用过程中遇到任何问题，或者有功能建议与优化想法，欢迎随时与我们联系。无论是 Bug 反馈、数据异常，还是新功能的需求，我们都非常乐意倾听。
      </p>
    </section>

    <section class="about-section">
      <h2>开发者联系</h2>
      <div class="contact-list">
        <a class="contact-row" href="mailto:390744119@qq.com">
          <span class="contact-label">电子邮箱</span>
          <span class="contact-value">390744119@qq.com</span>
        </a>
        <a class="contact-row" href="tel:18316628527">
          <span class="contact-label">联系电话</span>
          <span class="contact-value">18316628527</span>
        </a>
      </div>
    </section>
  </div>
</template>

<style scoped>
.about-page {
  max-width: 760px;
  padding: 8px 0 48px;
  animation: fadeIn 0.5s ease both;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.about-header {
  margin-bottom: 8px;
  animation: fadeUp 0.6s ease both;
}

.about-header h1 {
  margin: 0;
  font-size: clamp(32px, 3.2vw, 44px);
  font-weight: 700;
  line-height: 1.1;
  letter-spacing: -0.02em;
}

.about-subhead {
  margin: 10px 0 0;
  font-size: 16px;
  color: var(--muted);
  line-height: 1.5;
}

.about-section {
  padding: 32px 0;
  border-top: 1px solid var(--border);
  animation: fadeUp 0.6s ease both;
}

.about-section:nth-of-type(2) { animation-delay: 80ms; }
.about-section:nth-of-type(3) { animation-delay: 160ms; }
.about-section:nth-of-type(4) { animation-delay: 240ms; }

@keyframes fadeUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

.about-section h2 {
  margin: 0 0 14px;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted);
}

.about-lead {
  margin: 0 0 12px;
  font-size: 16px;
  line-height: 1.75;
  color: var(--text);
}

.about-body {
  margin: 0;
  font-size: 15px;
  line-height: 1.7;
  color: var(--muted);
}

.contact-list {
  display: grid;
  gap: 6px;
}

.contact-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 0;
  text-decoration: none;
  color: inherit;
  border-bottom: 1px solid transparent;
  transition: transform 0.2s ease, border-color 0.2s ease;
}

.contact-row:hover {
  transform: translateX(2px);
}

.contact-row:not(:last-child) {
  border-bottom-color: var(--border);
}

.contact-label {
  font-size: 14px;
  color: var(--muted);
  white-space: nowrap;
}

.contact-value {
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
  text-align: right;
  word-break: break-all;
  transition: color 0.2s ease;
}

.contact-row:hover .contact-value {
  color: #0ea5e9;
}

@media (max-width: 560px) {
  .contact-row {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  .contact-value {
    text-align: left;
  }
}
</style>
