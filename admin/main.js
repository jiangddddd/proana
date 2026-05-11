import "./style.css";

const API_BASE = location.port === "5174" ? "http://127.0.0.1:8000" : "/proana";

const GROUP_LABELS = {
  user: "用户与权限",
  portfolio: "组合与持仓",
  market: "市场主数据",
  snapshot: "快照与日志",
  scheduler: "任务与调度",
};

const schedulerState = {
  keyword: "",
  type: "",
  status: "",
  editingId: "",
  jobs: [],
};

let token = localStorage.getItem("admin_token") || "";
let tablesList = [];
let tableSchemas = {};
let currentRoute = { page: "sync", table: "", action: "", id: "" };
let jobTypes = [];
let jobTypeMap = {};
let jobPresets = [];
const tableStateMap = new Map();

function parseRoute() {
  const hash = location.hash.slice(1) || "sync";
  if (!hash.startsWith("table/")) {
    currentRoute = { page: hash, table: "", action: "", id: "" };
    return;
  }
  const parts = hash.split("/");
  currentRoute = { page: "table", table: parts[1] || "", action: parts[2] || "", id: parts[3] || "" };
}

async function apiRequest(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "请求失败");
  return data;
}

const apiGet = (path) => apiRequest(path);
const apiPost = (path, body) => apiRequest(path, body === undefined ? { method: "POST" } : {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});
const apiPut = (path, body) => apiRequest(path, {
  method: "PUT",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});
const apiDelete = (path) => apiRequest(path, { method: "DELETE" });

function esc(value) {
  const div = document.createElement("div");
  div.textContent = value ?? "";
  return div.innerHTML;
}

function fmtDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")} ${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`;
}

function toDateInput(value) {
  if (!value) return "";
  return String(value).slice(0, 10);
}

function toDatetimeInput(value) {
  if (!value) return "";
  return String(value).slice(0, 16);
}

function toQuery(params) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === "") return;
    search.set(key, String(value));
  });
  const text = search.toString();
  return text ? `?${text}` : "";
}

function toast(message, type = "success") {
  let container = document.querySelector(".toast-container");
  if (!container) {
    container = document.createElement("div");
    container.className = "toast-container";
    document.body.appendChild(container);
  }
  const item = document.createElement("div");
  item.className = `toast ${type}`;
  item.textContent = message;
  container.appendChild(item);
  setTimeout(() => item.remove(), 2600);
}

function getTableState(schema) {
  if (!tableStateMap.has(schema.key)) {
    const sort = schema.columns.some((column) => column.name === "updated_at")
      ? "updated_at"
      : (schema.columns.some((column) => column.name === "created_at") ? "created_at" : "");
    tableStateMap.set(schema.key, {
      page: 1,
      pageSize: 20,
      keyword: "",
      filterField: "",
      filterOperator: "contains",
      filterValue: "",
      sort,
      order: "desc",
      total: 0,
      items: [],
    });
  }
  return tableStateMap.get(schema.key);
}

function getOperatorOptions(kind) {
  if (kind === "integer" || kind === "float") {
    return [
      { value: "eq", label: "等于" },
      { value: "gt", label: "大于" },
      { value: "gte", label: "大于等于" },
      { value: "lt", label: "小于" },
      { value: "lte", label: "小于等于" },
    ];
  }
  if (kind === "date" || kind === "datetime") {
    return [
      { value: "eq", label: "等于" },
      { value: "gte", label: "晚于 / 不早于" },
      { value: "lte", label: "早于 / 不晚于" },
    ];
  }
  if (kind === "boolean") return [{ value: "eq", label: "状态匹配" }];
  return [
    { value: "contains", label: "包含" },
    { value: "eq", label: "等于" },
    { value: "starts", label: "前缀" },
    { value: "ends", label: "后缀" },
  ];
}

function getFilterField(schema, name) {
  return schema.columns.find((column) => column.name === name) || null;
}

function loginView() {
  return `
    <div class="login-screen">
      <div class="login-card">
        <div class="login-mark">A</div>
        <p class="login-eyebrow">ProAna ——个人投资者的智能资产管家</p>
        <h1>管理后台工作台</h1>
        <p class="login-subtitle">参考 RuoYi 的后台交互方式，统一处理同步、表数据和定时任务。</p>
        <form id="login-form" class="login-form">
          <div class="field-modern"><label>手机号</label><input id="mobile" type="text" placeholder="请输入手机号" required /></div>
          <div class="field-modern"><label>密码</label><input id="password" type="password" placeholder="请输入密码" required /></div>
          <button type="submit" class="btn-primary">登录后台</button>
          <div id="login-feedback" class="feedback"></div>
        </form>
      </div>
    </div>
  `;
}

function bindLogin() {
  document.getElementById("login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const feedback = document.getElementById("login-feedback");
    feedback.textContent = "";
    try {
      const res = await fetch(`${API_BASE}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          mobile: document.getElementById("mobile").value.trim(),
          password: document.getElementById("password").value,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.token) throw new Error(data.detail || "登录失败");
      token = data.token;
      localStorage.setItem("admin_token", token);
      render();
    } catch (error) {
      feedback.textContent = error.message;
    }
  });
}

async function loadTables() {
  if (tablesList.length) return;
  tablesList = await apiGet("/api/admin/tables");
  tablesList.sort((a, b) => {
    const groupCompare = (a.group || "").localeCompare(b.group || "", "zh-CN");
    if (groupCompare !== 0) return groupCompare;
    return a.name.localeCompare(b.name, "zh-CN");
  });
  tableSchemas = {};
  tablesList.forEach((table) => {
    tableSchemas[table.key] = table;
  });
}

async function loadJobTypes() {
  if (jobTypes.length) return;
  jobTypes = await apiGet("/api/scheduler-admin/job-types/meta");
  jobTypeMap = Object.fromEntries(jobTypes.map((item) => [item.key, item]));
}

async function loadJobPresets() {
  jobPresets = await apiGet("/api/scheduler-admin/job-presets");
}

function groupedNav() {
  const groups = {};
  tablesList.forEach((table) => {
    const key = table.group || "market";
    if (!groups[key]) groups[key] = [];
    groups[key].push(table);
  });
  return Object.entries(groups).map(([groupKey, items]) => `
    <div class="nav-group">
      <div class="nav-section-title">${esc(GROUP_LABELS[groupKey] || "数据管理")}</div>
      <div class="nav-list">
        ${items.map((item) => `
          <button class="nav-item ${currentRoute.page === "table" && currentRoute.table === item.key ? "active" : ""}" data-hash="#table/${item.key}">
            <span>${esc(item.name)}</span>
            <small>${esc(item.key)}</small>
          </button>
        `).join("")}
      </div>
    </div>
  `).join("");
}

function appShell() {
  return `
    <div class="layout" id="layout-root">
      <aside class="sidebar">
        <div class="brand">
          <div class="brand-mark">A</div>
          <div>
            <div class="brand-title">ProAna</div>
            <div class="brand-sub">个人投资者的智能资产管家</div>
          </div>
        </div>
        <div class="nav-group">
          <div class="nav-section-title">工作区</div>
          <div class="nav-list">
            <button class="nav-item ${currentRoute.page === "sync" ? "active" : ""}" data-hash="#sync"><span>数据同步</span><small>运维动作入口</small></button>
            <button class="nav-item ${currentRoute.page === "scheduler" ? "active" : ""}" data-hash="#scheduler"><span>定时任务</span><small>查询、编辑、启停任务</small></button>
          </div>
        </div>
        ${groupedNav()}
        <div class="sidebar-footer">
          <div class="sidebar-tip">注释：表修改页和定时任务页都按 RuoYi 常见后台结构整理成“查询条件 + 工具栏 + 表格 + 表单”。</div>
          <button id="logout-btn" class="btn-block btn-default" type="button">退出登录</button>
        </div>
      </aside>
      <main class="main">
        <div class="topbar">
          <button id="sidebar-toggle" class="sidebar-toggle" type="button">菜单</button>
          <div class="topbar-main">
            <div class="topbar-kicker">${currentRoute.page === "table" ? "数据管理" : "Admin Workspace"}</div>
            <h2 id="topbar-title">ProAna ——个人投资者的智能资产管家</h2>
          </div>
          <div class="topbar-actions" id="topbar-actions"></div>
        </div>
        <div class="content" id="page-root"></div>
      </main>
    </div>
  `;
}

function bindShell() {
  const layout = document.getElementById("layout-root");
  document.querySelectorAll(".nav-item").forEach((button) => {
    button.addEventListener("click", () => {
      layout.classList.remove("sidebar-open");
      location.hash = button.dataset.hash;
    });
  });
  document.getElementById("logout-btn").addEventListener("click", () => {
    token = "";
    localStorage.removeItem("admin_token");
    tablesList = [];
    tableSchemas = {};
    jobTypes = [];
    jobTypeMap = {};
    jobPresets = [];
    render();
  });
  document.getElementById("sidebar-toggle").addEventListener("click", () => {
    layout.classList.toggle("sidebar-open");
  });
}

function setTopbarActions(html = "") {
  document.getElementById("topbar-actions").innerHTML = html;
}

function renderHeader(title, desc, note, tags = []) {
  return `
    <div class="page-header">
      <div class="page-header-main">
        <h1>${esc(title)}</h1>
        <p>${esc(desc)}</p>
        <div class="page-tags">${tags.map((tag) => `<span>${esc(tag)}</span>`).join("")}</div>
      </div>
      <div class="page-note">注释：${esc(note)}</div>
    </div>
  `;
}

function syncView() {
  return `
    ${renderHeader("数据同步", "保留一个简洁的运维入口，适合手动补数据或排障前置操作。", "同步操作会直接调用后台接口，建议在低峰时段执行。", ["手动触发", "即时反馈"])}
    <section class="card card-hero">
      <div class="hero-main">
        <h3>交易日历同步</h3>
        <p>从外部数据源同步最新交易日历到本地数据库。建议在行情同步前执行，确保交易日基础数据完整。</p>
      </div>
      <button id="sync-btn" class="btn-primary" type="button">执行同步</button>
    </section>
  `;
}

function mountSync() {
  document.getElementById("sync-btn").addEventListener("click", async (event) => {
    const button = event.currentTarget;
    button.disabled = true;
    button.textContent = "同步中...";
    try {
      const result = await apiPost("/api/market-admin/sync/trade-calendar");
      toast(`同步完成，影响 ${result.rows_affected} 条记录`);
    } catch (error) {
      toast(error.message, "error");
    } finally {
      button.disabled = false;
      button.textContent = "执行同步";
    }
  });
}

function schedulerView() {
  return `
    ${renderHeader("定时任务", "参考 RuoYi 的“查询条件 + 工具栏 + 列表 + 编辑表单”结构。", "这里直接展示任务类型对应函数说明，方便快速判断每条任务的作用。", ["查询条件", "任务表格", "编辑表单"])}
    <section class="card card-query">
      <div class="panel-title">查询条件</div>
      <div class="query-grid">
        <div class="form-group"><label>任务名称</label><input id="scheduler-keyword" type="text" placeholder="输入任务名称关键字" /></div>
        <div class="form-group"><label>任务类型</label><select id="scheduler-type-filter"><option value="">全部类型</option>${jobTypes.map((item) => `<option value="${item.key}">${esc(item.label)}</option>`).join("")}</select></div>
        <div class="form-group"><label>状态</label><select id="scheduler-status-filter"><option value="">全部状态</option><option value="enabled">启用</option><option value="disabled">停用</option></select></div>
        <div class="query-actions"><button id="scheduler-search" class="btn-primary" type="button">查询</button><button id="scheduler-reset" class="btn-default" type="button">重置</button></div>
      </div>
      <div class="inline-note">注释：任务筛选先在前端完成，因为当前后台任务接口没有单独提供查询参数。</div>
    </section>
    <section class="card card-table">
      <div class="toolbar">
        <div class="toolbar-left"><button id="scheduler-create" class="btn-primary" type="button">新增任务</button><button id="scheduler-bootstrap" class="btn-default" type="button">导入代码预置</button><button id="scheduler-refresh" class="btn-default" type="button">刷新列表</button></div>
        <div class="toolbar-right">如果数据库里没有任务，这里可以直接把代码里的同步行情配置导入进来。</div>
      </div>
      <div id="scheduler-preset-wrap"></div>
      <div id="scheduler-guide" class="guide-grid"></div>
      <div class="table-wrap"><div id="scheduler-table-wrap"></div></div>
    </section>
    <section class="card card-form is-hidden" id="scheduler-form-card">
      <div class="toolbar">
        <div class="toolbar-left"><div class="panel-title" id="scheduler-form-title">新增任务</div></div>
        <div class="toolbar-left"><button id="scheduler-cancel" class="btn-default" type="button">取消</button></div>
      </div>
      <form id="scheduler-form" class="editor-form">
        <div class="editor-grid">
          <div class="form-group"><label>任务名称</label><input id="scheduler-name" type="text" placeholder="例如：每日盘后同步" required /></div>
          <div class="form-group"><label>任务类型</label><select id="scheduler-type" required>${jobTypes.map((item) => `<option value="${item.key}">${esc(item.label)}</option>`).join("")}</select></div>
          <div class="form-group"><label>Cron 表达式</label><input id="scheduler-cron" type="text" placeholder="例如：0 16 * * *" required /></div>
          <div class="form-group"><label>任务状态</label><select id="scheduler-enabled"><option value="true">启用</option><option value="false">停用</option></select></div>
          <div class="form-group full-span"><label>任务描述 <span class="optional">可选</span></label><textarea id="scheduler-description" rows="3" placeholder="写清楚用途，后续排障更直观"></textarea></div>
        </div>
        <div id="scheduler-type-note" class="inline-note"></div>
        <div class="form-actions"><button type="submit" class="btn-primary">保存任务</button></div>
      </form>
    </section>
  `;
}

function renderSchedulerGuide() {
  document.getElementById("scheduler-guide").innerHTML = jobTypes.map((item) => `
    <article class="guide-card">
      <strong>${esc(item.label)}</strong>
      <code>${esc(item.function_name)}</code>
      <p>${esc(item.description)}</p>
    </article>
  `).join("");
}

function renderSchedulerPresets() {
  const wrap = document.getElementById("scheduler-preset-wrap");
  if (!wrap) return;
  const linkedCount = jobPresets.filter((preset) => preset.exists).length;
  wrap.innerHTML = `
    <div class="preset-block">
      <div class="preset-header">
        <div>
          <strong>代码预置任务</strong>
          <p>这些是从代码层恢复出来的同步行情 / 盘后任务建议配置。</p>
        </div>
        <div class="preset-summary">共 ${jobPresets.length} 条预置，已入库 ${linkedCount} 条</div>
      </div>
      <div class="preset-grid">
        ${jobPresets.map((preset) => {
          const meta = jobTypeMap[preset.job_type] || {};
          return `
            <article class="preset-card ${preset.exists ? "is-linked" : ""}">
              <div class="preset-card-head">
                <strong>${esc(preset.name)}</strong>
                <div class="preset-meta">
                  <span class="status-badge neutral">代码预置</span>
                  <span class="status-badge ${preset.exists ? "on" : "off"}">${preset.exists ? "已入库" : "未入库"}</span>
                </div>
              </div>
              <code class="code-pill">${esc(preset.cron_expression)}</code>
              <p>${esc(preset.description)}</p>
              <div class="cell-subtle">任务类型：${esc(preset.job_type)}</div>
              <div class="cell-subtle">执行函数：${esc(meta.function_name || preset.job_type)}</div>
              ${preset.exists ? `<div class="cell-subtle">当前配置：${esc(preset.existing_name || preset.name)} / ${esc(preset.existing_cron_expression || preset.cron_expression)}</div>` : ""}
              <div class="preset-actions">
                ${preset.exists
                  ? `<button class="btn-default" type="button" data-preset-action="edit-existing" data-job-id="${preset.existing_job_id}" data-job-type="${preset.job_type}">编辑已入库任务</button>`
                  : `<button class="btn-default" type="button" data-preset-action="apply" data-job-type="${preset.job_type}">载入到新增表单</button>`}
              </div>
            </article>
          `;
        }).join("")}
      </div>
    </div>
  `;

  wrap.querySelectorAll("button[data-preset-action]").forEach((button) => {
    button.addEventListener("click", async () => {
      const preset = jobPresets.find((item) => item.job_type === button.dataset.jobType);
      if (!preset) return;
      if (button.dataset.presetAction === "apply") {
        openSchedulerForm({
          name: preset.name,
          job_type: preset.job_type,
          cron_expression: preset.cron_expression,
          is_enabled: preset.is_enabled,
          description: preset.description,
        });
        toast(`已载入 ${preset.name} 预置配置`);
        return;
      }

      const jobId = button.dataset.jobId;
      if (!jobId) return;
      let job = schedulerState.jobs.find((item) => item.id === jobId);
      if (!job) {
        try {
          job = await apiGet(`/api/scheduler-admin/jobs/${jobId}`);
        } catch (error) {
          toast(error.message, "error");
          return;
        }
      }
      openSchedulerForm(job);
      toast(`已打开 ${job.name} 配置`);
    });
  });
}

function setSchedulerTypeNote() {
  const meta = jobTypeMap[document.getElementById("scheduler-type").value];
  const el = document.getElementById("scheduler-type-note");
  if (!meta) {
    el.textContent = "注释：选择任务类型后，这里会展示后台函数用途。";
    return;
  }
  el.innerHTML = `注释：<strong>${esc(meta.label)}</strong> 会调用 <code>${esc(meta.function_name)}</code>，主要用于 ${esc(meta.description)}`;
}

function openSchedulerForm(job = null) {
  schedulerState.editingId = job?.id || "";
  document.getElementById("scheduler-form-card").classList.remove("is-hidden");
  document.getElementById("scheduler-form-title").textContent = job ? "编辑任务" : "新增任务";
  document.getElementById("scheduler-name").value = job?.name || "";
  document.getElementById("scheduler-type").value = job?.job_type || (jobTypes[0]?.key || "");
  document.getElementById("scheduler-cron").value = job?.cron_expression || "0 16 * * *";
  document.getElementById("scheduler-enabled").value = String(job?.is_enabled ?? true);
  document.getElementById("scheduler-description").value = job?.description || "";
  setSchedulerTypeNote();
  document.getElementById("scheduler-form-card").scrollIntoView({ behavior: "smooth", block: "start" });
}

function closeSchedulerForm() {
  schedulerState.editingId = "";
  document.getElementById("scheduler-form-card").classList.add("is-hidden");
}

function getFilteredSchedulerJobs() {
  return schedulerState.jobs.filter((job) => {
    const byKeyword = schedulerState.keyword ? job.name.includes(schedulerState.keyword) : true;
    const byType = schedulerState.type ? job.job_type === schedulerState.type : true;
    const byStatus = schedulerState.status
      ? (schedulerState.status === "enabled" ? job.is_enabled : !job.is_enabled)
      : true;
    return byKeyword && byType && byStatus;
  });
}

function renderSchedulerTable() {
  const jobs = getFilteredSchedulerJobs();
  const wrap = document.getElementById("scheduler-table-wrap");
  if (!jobs.length) {
    wrap.innerHTML = `<div class="empty-state">没有匹配当前条件的定时任务。</div>`;
    return;
  }

  wrap.innerHTML = `
    <table class="data-table">
      <thead>
        <tr>
          <th>任务名称</th>
          <th>函数能力</th>
          <th>Cron 表达式</th>
          <th>状态</th>
          <th>最近执行</th>
          <th>操作</th>
        </tr>
      </thead>
      <tbody>
        ${jobs.map((job) => {
          const meta = jobTypeMap[job.job_type] || {};
          return `
            <tr>
              <td><strong>${esc(job.name)}</strong><span class="cell-subtle">${esc(job.description || "未填写任务描述")}</span></td>
              <td><strong>${esc(meta.label || job.job_type)}</strong><code class="code-pill">${esc(meta.function_name || job.job_type)}</code><span class="cell-subtle">${esc(meta.description || "通过调度器执行对应后台逻辑。")}</span></td>
              <td><code class="code-pill">${esc(job.cron_expression)}</code></td>
              <td><span class="status-badge ${job.is_enabled ? "on" : "off"}">${job.is_enabled ? "启用" : "停用"}</span></td>
              <td><strong>${fmtDate(job.last_run_at)}</strong><span class="cell-subtle">${esc(job.last_run_message || "暂无执行记录")}</span></td>
              <td>
                <div class="row-actions">
                  <button class="action-link" data-action="edit" data-id="${job.id}" type="button">编辑</button>
                  <button class="action-link" data-action="run" data-id="${job.id}" type="button">执行</button>
                  <button class="action-link" data-action="toggle" data-id="${job.id}" type="button">${job.is_enabled ? "停用" : "启用"}</button>
                  <button class="action-link danger" data-action="delete" data-id="${job.id}" type="button">删除</button>
                </div>
              </td>
            </tr>
          `;
        }).join("")}
      </tbody>
    </table>
  `;

  wrap.querySelectorAll("button[data-action]").forEach((button) => {
    button.addEventListener("click", async () => {
      const job = schedulerState.jobs.find((item) => item.id === button.dataset.id);
      if (!job) return;
      try {
        if (button.dataset.action === "edit") {
          openSchedulerForm(job);
          return;
        }
        if (button.dataset.action === "run") await apiPost(`/api/scheduler-admin/jobs/${job.id}/run`);
        if (button.dataset.action === "toggle") await apiPost(`/api/scheduler-admin/jobs/${job.id}/toggle`);
        if (button.dataset.action === "delete") {
          if (!confirm("确定删除这条任务吗？")) return;
          await apiDelete(`/api/scheduler-admin/jobs/${job.id}`);
        }
        toast("任务操作已完成");
        await loadJobPresets();
        renderSchedulerPresets();
        await loadSchedulerJobs();
      } catch (error) {
        toast(error.message, "error");
      }
    });
  });
}

async function loadSchedulerJobs() {
  schedulerState.jobs = await apiGet("/api/scheduler-admin/jobs");
  renderSchedulerTable();
}

async function mountScheduler() {
  await loadJobTypes();
  await loadJobPresets();
  renderSchedulerPresets();
  renderSchedulerGuide();
  document.getElementById("scheduler-type").addEventListener("change", setSchedulerTypeNote);
  setSchedulerTypeNote();

  document.getElementById("scheduler-search").addEventListener("click", () => {
    schedulerState.keyword = document.getElementById("scheduler-keyword").value.trim();
    schedulerState.type = document.getElementById("scheduler-type-filter").value;
    schedulerState.status = document.getElementById("scheduler-status-filter").value;
    renderSchedulerTable();
  });

  document.getElementById("scheduler-reset").addEventListener("click", () => {
    schedulerState.keyword = "";
    schedulerState.type = "";
    schedulerState.status = "";
    document.getElementById("scheduler-keyword").value = "";
    document.getElementById("scheduler-type-filter").value = "";
    document.getElementById("scheduler-status-filter").value = "";
    renderSchedulerTable();
  });

  document.getElementById("scheduler-create").addEventListener("click", () => openSchedulerForm());
  document.getElementById("scheduler-bootstrap").addEventListener("click", async () => {
    try {
      const result = await apiPost("/api/scheduler-admin/job-presets/bootstrap");
      const names = (result.created_names || []).slice(0, 3).join("、");
      const summary = result.created
        ? `已导入 ${result.created} 条预置任务${names ? `：${names}` : ""}`
        : "所有预置任务都已存在";
      toast(summary);
      await loadJobPresets();
      renderSchedulerPresets();
      await loadSchedulerJobs();
    } catch (error) {
      toast(error.message, "error");
    }
  });
  document.getElementById("scheduler-refresh").addEventListener("click", async () => loadSchedulerJobs());
  document.getElementById("scheduler-cancel").addEventListener("click", () => closeSchedulerForm());

  document.getElementById("scheduler-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {
      name: document.getElementById("scheduler-name").value.trim(),
      job_type: document.getElementById("scheduler-type").value,
      cron_expression: document.getElementById("scheduler-cron").value.trim(),
      is_enabled: document.getElementById("scheduler-enabled").value === "true",
      description: document.getElementById("scheduler-description").value.trim() || null,
    };
    try {
      if (schedulerState.editingId) await apiPut(`/api/scheduler-admin/jobs/${schedulerState.editingId}`, payload);
      else await apiPost("/api/scheduler-admin/jobs", payload);
      toast("任务保存成功");
      closeSchedulerForm();
      await loadJobPresets();
      renderSchedulerPresets();
      await loadSchedulerJobs();
    } catch (error) {
      toast(error.message, "error");
    }
  });

  await loadSchedulerJobs();
}

function tableBrowserView(schema) {
  const state = getTableState(schema);
  return `
    ${renderHeader(schema.name, schema.description || `当前页面用于维护 ${schema.key} 表数据。`, "这一页按 RuoYi 的“查询条件 + 操作按钮 + 结果表格”布局整理。", [schema.key, schema.editable === false ? "只读表" : "可维护"])}
    <section class="card card-query">
      <div class="panel-title">查询条件</div>
      <div class="query-grid">
        <div class="form-group"><label>关键字</label><input id="table-keyword" type="text" value="${esc(state.keyword)}" placeholder="模糊搜索常用字段" /></div>
        <div class="form-group"><label>筛选字段</label><select id="table-filter-field"><option value="">不按字段筛选</option>${schema.columns.map((column) => `<option value="${column.name}" ${state.filterField === column.name ? "selected" : ""}>${esc(column.name)}</option>`).join("")}</select></div>
        <div id="table-filter-operator-slot"></div>
        <div id="table-filter-value-slot"></div>
        <div class="form-group"><label>排序字段</label><select id="table-sort"><option value="">默认排序</option>${schema.columns.map((column) => `<option value="${column.name}" ${state.sort === column.name ? "selected" : ""}>${esc(column.name)}</option>`).join("")}</select></div>
        <div class="form-group"><label>排序方向</label><select id="table-order"><option value="desc" ${state.order === "desc" ? "selected" : ""}>倒序</option><option value="asc" ${state.order === "asc" ? "selected" : ""}>正序</option></select></div>
        <div class="form-group"><label>每页条数</label><select id="table-page-size">${[20, 50, 100].map((size) => `<option value="${size}" ${state.pageSize === size ? "selected" : ""}>${size}</option>`).join("")}</select></div>
        <div class="query-actions"><button id="table-search" class="btn-primary" type="button">查询</button><button id="table-reset" class="btn-default" type="button">重置</button></div>
      </div>
      <div class="inline-note">注释：字段筛选会走服务端接口，所以不是只筛当前页。</div>
    </section>
    <section class="card card-table">
      <div class="toolbar">
        <div class="toolbar-left">${schema.editable === false ? "" : `<button id="table-create" class="btn-primary" type="button">新增记录</button>`}<button id="table-refresh" class="btn-default" type="button">刷新列表</button></div>
        <div class="toolbar-right">共 <span id="table-total">0</span> 条记录</div>
      </div>
      <div class="table-wrap"><div id="table-wrap"></div></div>
      <div id="table-pager" class="pager"></div>
    </section>
  `;
}

function renderTableFilterControls(schema, state) {
  const field = getFilterField(schema, state.filterField);
  const kind = field?.kind || "string";
  const operators = field ? getOperatorOptions(kind) : [];
  if (!operators.some((item) => item.value === state.filterOperator)) state.filterOperator = operators[0]?.value || "contains";

  document.getElementById("table-filter-operator-slot").innerHTML = `
    <div class="form-group">
      <label>筛选方式</label>
      <select id="table-filter-operator" ${field ? "" : "disabled"}>
        ${operators.length ? operators.map((item) => `<option value="${item.value}" ${state.filterOperator === item.value ? "selected" : ""}>${esc(item.label)}</option>`).join("") : `<option value="">先选择字段</option>`}
      </select>
    </div>
  `;

  let control = `<input id="table-filter-value" type="text" value="${esc(state.filterValue)}" placeholder="输入筛选值" ${field ? "" : "disabled"} />`;
  if (field?.kind === "boolean") {
    control = `<select id="table-filter-value"><option value="">全部</option><option value="true" ${String(state.filterValue) === "true" ? "selected" : ""}>启用 / 是</option><option value="false" ${String(state.filterValue) === "false" ? "selected" : ""}>停用 / 否</option></select>`;
  } else if (field?.kind === "integer" || field?.kind === "float") {
    control = `<input id="table-filter-value" type="number" value="${esc(state.filterValue)}" placeholder="输入数值" />`;
  } else if (field?.kind === "date") {
    control = `<input id="table-filter-value" type="date" value="${esc(state.filterValue)}" />`;
  } else if (field?.kind === "datetime") {
    control = `<input id="table-filter-value" type="datetime-local" value="${esc(state.filterValue)}" />`;
  }

  document.getElementById("table-filter-value-slot").innerHTML = `
    <div class="form-group">
      <label>筛选值</label>
      ${control}
    </div>
  `;

  document.getElementById("table-filter-field").addEventListener("change", () => {
    state.filterField = document.getElementById("table-filter-field").value;
    state.filterValue = "";
    renderTableFilterControls(schema, state);
  });
}

function getVisibleColumns(schema) {
  const columns = schema.columns.filter((column) => column.primary_key || !["json"].includes(column.kind));
  return (columns.length ? columns : schema.columns).slice(0, 10);
}

function formatCellValue(value, kind) {
  if (value === null || value === undefined || value === "") return "—";
  if (kind === "boolean") return value ? "是 / 启用" : "否 / 停用";
  if (kind === "datetime") return fmtDate(value);
  if (typeof value === "object") return JSON.stringify(value).slice(0, 60);
  if (kind === "text") return String(value);
  return String(value).slice(0, 60);
}

function renderTableItems(schema, state) {
  const wrap = document.getElementById("table-wrap");
  if (!state.items.length) {
    wrap.innerHTML = `<div class="empty-state">没有匹配当前条件的数据。</div>`;
    return;
  }

  const columns = getVisibleColumns(schema);
  const primaryKey = schema.primary_keys[0];
  wrap.innerHTML = `
    <table class="data-table">
      <thead>
        <tr>
          ${columns.map((column) => `<th>${esc(column.name)}</th>`).join("")}
          ${schema.editable === false ? "" : "<th>操作</th>"}
        </tr>
      </thead>
      <tbody>
        ${state.items.map((row) => `
          <tr>
            ${columns.map((column) => {
              const val = formatCellValue(row[column.name], column.kind);
              if (column.kind === "text") return `<td><pre class="text-cell">${esc(val)}</pre></td>`;
              return `<td>${esc(val)}</td>`;
            }).join("")}
            ${schema.editable === false ? "" : `<td><div class="row-actions"><button class="action-link" data-action="edit" data-id="${row[primaryKey]}" type="button">编辑</button><button class="action-link danger" data-action="delete" data-id="${row[primaryKey]}" type="button">删除</button></div></td>`}
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;

  wrap.querySelectorAll("button[data-action]").forEach((button) => {
    button.addEventListener("click", async () => {
      if (button.dataset.action === "edit") {
        location.hash = `table/${schema.key}/edit/${button.dataset.id}`;
        return;
      }
      if (!confirm("确定删除这条记录吗？")) return;
      try {
        await apiDelete(`/api/admin/${schema.key}/${button.dataset.id}`);
        toast("记录删除成功");
        await loadTableData(schema, state);
      } catch (error) {
        toast(error.message, "error");
      }
    });
  });
}

function renderTablePager(schema, state) {
  const totalPages = Math.max(1, Math.ceil(state.total / state.pageSize));
  const pager = document.getElementById("table-pager");
  pager.innerHTML = `
    <button class="btn-default" type="button" ${state.page <= 1 ? "disabled" : ""} data-page="${state.page - 1}">上一页</button>
    <span class="pager-info">第 ${state.page} / ${totalPages} 页</span>
    <button class="btn-default" type="button" ${state.page >= totalPages ? "disabled" : ""} data-page="${state.page + 1}">下一页</button>
  `;
  pager.querySelectorAll("button[data-page]").forEach((button) => {
    button.addEventListener("click", async () => {
      state.page = parseInt(button.dataset.page, 10);
      await loadTableData(schema, state);
    });
  });
}

async function loadTableData(schema, state) {
  const data = await apiGet(`/api/admin/${schema.key}${toQuery({
    page: state.page,
    page_size: state.pageSize,
    keyword: state.keyword,
    filter_field: state.filterField,
    filter_operator: state.filterOperator,
    filter_value: state.filterValue,
    sort: state.sort,
    order: state.order,
  })}`);
  state.total = data.total;
  state.items = data.items;
  document.getElementById("table-total").textContent = String(state.total);
  renderTableItems(schema, state);
  renderTablePager(schema, state);
}

function rootToTable(tableKey) {
  location.hash = `table/${tableKey}`;
}

async function mountTableBrowser(schema) {
  const state = getTableState(schema);
  renderTableFilterControls(schema, state);

  document.getElementById("table-search").addEventListener("click", async () => {
    state.keyword = document.getElementById("table-keyword").value.trim();
    state.filterField = document.getElementById("table-filter-field").value;
    state.filterOperator = document.getElementById("table-filter-operator")?.value || "contains";
    state.filterValue = document.getElementById("table-filter-value")?.value || "";
    state.sort = document.getElementById("table-sort").value;
    state.order = document.getElementById("table-order").value;
    state.pageSize = parseInt(document.getElementById("table-page-size").value, 10);
    state.page = 1;
    await loadTableData(schema, state);
  });

  document.getElementById("table-reset").addEventListener("click", async () => {
    tableStateMap.delete(schema.key);
    await render();
  });

  document.getElementById("table-refresh").addEventListener("click", async () => {
    await loadTableData(schema, state);
  });

  const createButton = document.getElementById("table-create");
  if (createButton) createButton.addEventListener("click", () => {
    location.hash = `table/${schema.key}/new`;
  });

  await loadTableData(schema, state);
}

function tableFormView(schema, isEdit) {
  return `
    ${renderHeader(`${isEdit ? "编辑" : "新增"} ${schema.name}`, schema.description || `维护 ${schema.key} 表中的单条记录。`, "表单页参考 RuoYi 的新增 / 编辑页，重点突出基础字段、说明和操作按钮。", [schema.key, isEdit ? "编辑模式" : "新增模式"])}
    <section class="card card-form">
      <div class="toolbar">
        <div class="toolbar-left"><div class="panel-title">基础信息</div></div>
        <div class="toolbar-left"><button id="table-form-cancel-top" class="btn-default" type="button">返回列表</button></div>
      </div>
      <form id="table-form" class="editor-form">
        <div id="table-form-fields" class="editor-grid"></div>
        <div class="inline-note">注释：编辑态主键字段默认锁定，系统时间字段不会在这里暴露。</div>
        <div class="form-actions"><button type="submit" class="btn-primary">保存</button><button id="table-form-cancel" class="btn-default" type="button">取消</button></div>
      </form>
    </section>
  `;
}

async function mountTableForm(schema, id) {
  const isEdit = Boolean(id);
  const pkSet = new Set(schema.primary_keys);
  const columns = schema.columns.filter((column) => !["created_at", "updated_at"].includes(column.name));
  const container = document.getElementById("table-form-fields");

  container.innerHTML = columns.map((column) => {
    const disabled = isEdit && pkSet.has(column.name) ? "disabled" : "";
    const required = column.nullable === false && !pkSet.has(column.name) ? "required" : "";
    if (column.kind === "boolean") return `<div class="form-group"><label>${esc(column.name)}</label><label class="checkbox-field"><input id="field-${column.name}" type="checkbox" ${disabled} /><span>是 / 启用</span></label></div>`;
    if (column.kind === "json" || column.kind === "text") return `<div class="form-group full-span"><label>${esc(column.name)}${pkSet.has(column.name) ? ' <span class="optional">主键</span>' : ""}</label><textarea id="field-${column.name}" rows="${column.kind === "text" ? 15 : 5}" ${disabled} ${required} placeholder="${column.kind === "json" ? "请输入合法 JSON 文本" : ""}"></textarea></div>`;
    const type = column.kind === "date" ? "date" : column.kind === "datetime" ? "datetime-local" : (column.kind === "integer" || column.kind === "float" ? "number" : "text");
    return `<div class="form-group"><label>${esc(column.name)}${pkSet.has(column.name) ? ' <span class="optional">主键</span>' : ""}</label><input id="field-${column.name}" type="${type}" ${disabled} ${required} /></div>`;
  }).join("");

  if (isEdit) {
    const row = await apiGet(`/api/admin/${schema.key}/${id}`);
    columns.forEach((column) => {
      const field = document.getElementById(`field-${column.name}`);
      if (!field) return;
      const value = row[column.name];
      if (column.kind === "boolean") field.checked = !!value;
      else if (value !== null && value !== undefined) {
        if (typeof value === "object") field.value = JSON.stringify(value, null, 2);
        else if (column.kind === "date") field.value = toDateInput(value);
        else if (column.kind === "datetime") field.value = toDatetimeInput(value);
        else field.value = String(value);
      }
    });
  }

  const backToList = () => rootToTable(schema.key);
  document.getElementById("table-form-cancel-top").addEventListener("click", backToList);
  document.getElementById("table-form-cancel").addEventListener("click", backToList);

  document.getElementById("table-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {};
    columns.forEach((column) => {
      const field = document.getElementById(`field-${column.name}`);
      if (!field) return;
      if (column.kind === "boolean") payload[column.name] = field.checked;
      else payload[column.name] = field.value.trim() === "" ? null : field.value.trim();
    });
    try {
      if (isEdit) await apiPut(`/api/admin/${schema.key}/${id}`, payload);
      else await apiPost(`/api/admin/${schema.key}`, payload);
      toast("保存成功");
      rootToTable(schema.key);
    } catch (error) {
      toast(error.message, "error");
    }
  });
}

async function mountPage() {
  await loadTables();
  const root = document.getElementById("page-root");
  const topbarTitle = document.getElementById("topbar-title");
  setTopbarActions("");

  if (currentRoute.page === "sync") {
    topbarTitle.textContent = "数据同步";
    root.innerHTML = syncView();
    mountSync();
    return;
  }

  if (currentRoute.page === "scheduler") {
    topbarTitle.textContent = "定时任务";
    await loadJobTypes();
    root.innerHTML = schedulerView();
    await mountScheduler();
    return;
  }

  if (currentRoute.page !== "table") {
    location.hash = "#sync";
    return;
  }

  const schema = tableSchemas[currentRoute.table];
  if (!schema) {
    topbarTitle.textContent = "表不存在";
    root.innerHTML = `<div class="empty-state">没有找到这个表，请从左侧重新选择。</div>`;
    return;
  }

  topbarTitle.textContent = schema.name;
  if (currentRoute.action === "new") {
    root.innerHTML = tableFormView(schema, false);
    await mountTableForm(schema, "");
    return;
  }

  if (currentRoute.action === "edit" && currentRoute.id) {
    root.innerHTML = tableFormView(schema, true);
    await mountTableForm(schema, currentRoute.id);
    return;
  }

  root.innerHTML = tableBrowserView(schema);
  await mountTableBrowser(schema);
}

async function render() {
  parseRoute();
  const app = document.getElementById("app");
  if (!token) {
    app.innerHTML = loginView();
    bindLogin();
    return;
  }
  app.innerHTML = appShell();
  bindShell();
  await mountPage();
}

window.addEventListener("hashchange", () => render());
render();
