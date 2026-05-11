(function(){const a=document.createElement("link").relList;if(a&&a.supports&&a.supports("modulepreload"))return;for(const i of document.querySelectorAll('link[rel="modulepreload"]'))n(i);new MutationObserver(i=>{for(const d of i)if(d.type==="childList")for(const o of d.addedNodes)o.tagName==="LINK"&&o.rel==="modulepreload"&&n(o)}).observe(document,{childList:!0,subtree:!0});function t(i){const d={};return i.integrity&&(d.integrity=i.integrity),i.referrerPolicy&&(d.referrerPolicy=i.referrerPolicy),i.crossOrigin==="use-credentials"?d.credentials="include":i.crossOrigin==="anonymous"?d.credentials="omit":d.credentials="same-origin",d}function n(i){if(i.ep)return;i.ep=!0;const d=t(i);fetch(i.href,d)}})();const A=location.port==="5174"?"http://127.0.0.1:8000":"",z={user:"用户与权限",portfolio:"组合与持仓",market:"市场主数据",snapshot:"快照与日志",scheduler:"任务与调度"},s={keyword:"",type:"",status:"",editingId:"",jobs:[]};let h=localStorage.getItem("admin_token")||"",y=[],_={},p={page:"sync",table:"",action:"",id:""},f=[],w={},g=[];const B=new Map;function Y(){const e=location.hash.slice(1)||"sync";if(!e.startsWith("table/")){p={page:e,table:"",action:"",id:""};return}const a=e.split("/");p={page:"table",table:a[1]||"",action:a[2]||"",id:a[3]||""}}async function x(e,a={}){const t={...a.headers||{}};h&&(t.Authorization=`Bearer ${h}`);const n=await fetch(`${A}${e}`,{...a,headers:t}),i=await n.json();if(!n.ok)throw new Error(i.detail||"请求失败");return i}const v=e=>x(e),$=(e,a)=>x(e,a===void 0?{method:"POST"}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(a)}),N=(e,a)=>x(e,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(a)}),V=e=>x(e,{method:"DELETE"});function l(e){const a=document.createElement("div");return a.textContent=e??"",a.innerHTML}function F(e){if(!e)return"—";const a=new Date(e);return Number.isNaN(a.getTime())?String(e):`${a.getFullYear()}-${String(a.getMonth()+1).padStart(2,"0")}-${String(a.getDate()).padStart(2,"0")} ${String(a.getHours()).padStart(2,"0")}:${String(a.getMinutes()).padStart(2,"0")}`}function G(e){return e?String(e).slice(0,10):""}function K(e){return e?String(e).slice(0,16):""}function U(e){const a=new URLSearchParams;Object.entries(e).forEach(([n,i])=>{i==null||i===""||a.set(n,String(i))});const t=a.toString();return t?`?${t}`:""}function b(e,a="success"){let t=document.querySelector(".toast-container");t||(t=document.createElement("div"),t.className="toast-container",document.body.appendChild(t));const n=document.createElement("div");n.className=`toast ${a}`,n.textContent=e,t.appendChild(n),setTimeout(()=>n.remove(),2600)}function D(e){if(!B.has(e.key)){const a=e.columns.some(t=>t.name==="updated_at")?"updated_at":e.columns.some(t=>t.name==="created_at")?"created_at":"";B.set(e.key,{page:1,pageSize:20,keyword:"",filterField:"",filterOperator:"contains",filterValue:"",sort:a,order:"desc",total:0,items:[]})}return B.get(e.key)}function W(e){return e==="integer"||e==="float"?[{value:"eq",label:"等于"},{value:"gt",label:"大于"},{value:"gte",label:"大于等于"},{value:"lt",label:"小于"},{value:"lte",label:"小于等于"}]:e==="date"||e==="datetime"?[{value:"eq",label:"等于"},{value:"gte",label:"晚于 / 不早于"},{value:"lte",label:"早于 / 不晚于"}]:e==="boolean"?[{value:"eq",label:"状态匹配"}]:[{value:"contains",label:"包含"},{value:"eq",label:"等于"},{value:"starts",label:"前缀"},{value:"ends",label:"后缀"}]}function Q(e,a){return e.columns.find(t=>t.name===a)||null}function X(){return`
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
  `}function Z(){document.getElementById("login-form").addEventListener("submit",async e=>{e.preventDefault();const a=document.getElementById("login-feedback");a.textContent="";try{const t=await fetch(`${A}/api/auth/login`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({mobile:document.getElementById("mobile").value.trim(),password:document.getElementById("password").value})}),n=await t.json();if(!t.ok||!n.token)throw new Error(n.detail||"登录失败");h=n.token,localStorage.setItem("admin_token",h),I()}catch(t){a.textContent=t.message}})}async function ee(){y.length||(y=await v("/api/admin/tables"),y.sort((e,a)=>{const t=(e.group||"").localeCompare(a.group||"","zh-CN");return t!==0?t:e.name.localeCompare(a.name,"zh-CN")}),_={},y.forEach(e=>{_[e.key]=e}))}async function J(){f.length||(f=await v("/api/scheduler-admin/job-types/meta"),w=Object.fromEntries(f.map(e=>[e.key,e])))}async function S(){g=await v("/api/scheduler-admin/job-presets")}function te(){const e={};return y.forEach(a=>{const t=a.group||"market";e[t]||(e[t]=[]),e[t].push(a)}),Object.entries(e).map(([a,t])=>`
    <div class="nav-group">
      <div class="nav-section-title">${l(z[a]||"数据管理")}</div>
      <div class="nav-list">
        ${t.map(n=>`
          <button class="nav-item ${p.page==="table"&&p.table===n.key?"active":""}" data-hash="#table/${n.key}">
            <span>${l(n.name)}</span>
            <small>${l(n.key)}</small>
          </button>
        `).join("")}
      </div>
    </div>
  `).join("")}function ae(){return`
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
            <button class="nav-item ${p.page==="sync"?"active":""}" data-hash="#sync"><span>数据同步</span><small>运维动作入口</small></button>
            <button class="nav-item ${p.page==="scheduler"?"active":""}" data-hash="#scheduler"><span>定时任务</span><small>查询、编辑、启停任务</small></button>
          </div>
        </div>
        ${te()}
        <div class="sidebar-footer">
          <div class="sidebar-tip">注释：表修改页和定时任务页都按 RuoYi 常见后台结构整理成“查询条件 + 工具栏 + 表格 + 表单”。</div>
          <button id="logout-btn" class="btn-block btn-default" type="button">退出登录</button>
        </div>
      </aside>
      <main class="main">
        <div class="topbar">
          <button id="sidebar-toggle" class="sidebar-toggle" type="button">菜单</button>
          <div class="topbar-main">
            <div class="topbar-kicker">${p.page==="table"?"数据管理":"Admin Workspace"}</div>
            <h2 id="topbar-title">ProAna ——个人投资者的智能资产管家</h2>
          </div>
          <div class="topbar-actions" id="topbar-actions"></div>
        </div>
        <div class="content" id="page-root"></div>
      </main>
    </div>
  `}function ne(){const e=document.getElementById("layout-root");document.querySelectorAll(".nav-item").forEach(a=>{a.addEventListener("click",()=>{e.classList.remove("sidebar-open"),location.hash=a.dataset.hash})}),document.getElementById("logout-btn").addEventListener("click",()=>{h="",localStorage.removeItem("admin_token"),y=[],_={},f=[],w={},g=[],I()}),document.getElementById("sidebar-toggle").addEventListener("click",()=>{e.classList.toggle("sidebar-open")})}function ie(e=""){document.getElementById("topbar-actions").innerHTML=e}function C(e,a,t,n=[]){return`
    <div class="page-header">
      <div class="page-header-main">
        <h1>${l(e)}</h1>
        <p>${l(a)}</p>
        <div class="page-tags">${n.map(i=>`<span>${l(i)}</span>`).join("")}</div>
      </div>
      <div class="page-note">注释：${l(t)}</div>
    </div>
  `}function le(){return`
    ${C("数据同步","保留一个简洁的运维入口，适合手动补数据或排障前置操作。","同步操作会直接调用后台接口，建议在低峰时段执行。",["手动触发","即时反馈"])}
    <section class="card card-hero">
      <div class="hero-main">
        <h3>交易日历同步</h3>
        <p>从外部数据源同步最新交易日历到本地数据库。建议在行情同步前执行，确保交易日基础数据完整。</p>
      </div>
      <button id="sync-btn" class="btn-primary" type="button">执行同步</button>
    </section>
  `}function de(){document.getElementById("sync-btn").addEventListener("click",async e=>{const a=e.currentTarget;a.disabled=!0,a.textContent="同步中...";try{const t=await $("/api/market-admin/sync/trade-calendar");b(`同步完成，影响 ${t.rows_affected} 条记录`)}catch(t){b(t.message,"error")}finally{a.disabled=!1,a.textContent="执行同步"}})}function re(){return`
    ${C("定时任务","参考 RuoYi 的“查询条件 + 工具栏 + 列表 + 编辑表单”结构。","这里直接展示任务类型对应函数说明，方便快速判断每条任务的作用。",["查询条件","任务表格","编辑表单"])}
    <section class="card card-query">
      <div class="panel-title">查询条件</div>
      <div class="query-grid">
        <div class="form-group"><label>任务名称</label><input id="scheduler-keyword" type="text" placeholder="输入任务名称关键字" /></div>
        <div class="form-group"><label>任务类型</label><select id="scheduler-type-filter"><option value="">全部类型</option>${f.map(e=>`<option value="${e.key}">${l(e.label)}</option>`).join("")}</select></div>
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
          <div class="form-group"><label>任务类型</label><select id="scheduler-type" required>${f.map(e=>`<option value="${e.key}">${l(e.label)}</option>`).join("")}</select></div>
          <div class="form-group"><label>Cron 表达式</label><input id="scheduler-cron" type="text" placeholder="例如：0 16 * * *" required /></div>
          <div class="form-group"><label>任务状态</label><select id="scheduler-enabled"><option value="true">启用</option><option value="false">停用</option></select></div>
          <div class="form-group full-span"><label>任务描述 <span class="optional">可选</span></label><textarea id="scheduler-description" rows="3" placeholder="写清楚用途，后续排障更直观"></textarea></div>
        </div>
        <div id="scheduler-type-note" class="inline-note"></div>
        <div class="form-actions"><button type="submit" class="btn-primary">保存任务</button></div>
      </form>
    </section>
  `}function oe(){document.getElementById("scheduler-guide").innerHTML=f.map(e=>`
    <article class="guide-card">
      <strong>${l(e.label)}</strong>
      <code>${l(e.function_name)}</code>
      <p>${l(e.description)}</p>
    </article>
  `).join("")}function L(){const e=document.getElementById("scheduler-preset-wrap");if(!e)return;const a=g.filter(t=>t.exists).length;e.innerHTML=`
    <div class="preset-block">
      <div class="preset-header">
        <div>
          <strong>代码预置任务</strong>
          <p>这些是从代码层恢复出来的同步行情 / 盘后任务建议配置。</p>
        </div>
        <div class="preset-summary">共 ${g.length} 条预置，已入库 ${a} 条</div>
      </div>
      <div class="preset-grid">
        ${g.map(t=>{const n=w[t.job_type]||{};return`
            <article class="preset-card ${t.exists?"is-linked":""}">
              <div class="preset-card-head">
                <strong>${l(t.name)}</strong>
                <div class="preset-meta">
                  <span class="status-badge neutral">代码预置</span>
                  <span class="status-badge ${t.exists?"on":"off"}">${t.exists?"已入库":"未入库"}</span>
                </div>
              </div>
              <code class="code-pill">${l(t.cron_expression)}</code>
              <p>${l(t.description)}</p>
              <div class="cell-subtle">任务类型：${l(t.job_type)}</div>
              <div class="cell-subtle">执行函数：${l(n.function_name||t.job_type)}</div>
              ${t.exists?`<div class="cell-subtle">当前配置：${l(t.existing_name||t.name)} / ${l(t.existing_cron_expression||t.cron_expression)}</div>`:""}
              <div class="preset-actions">
                ${t.exists?`<button class="btn-default" type="button" data-preset-action="edit-existing" data-job-id="${t.existing_job_id}" data-job-type="${t.job_type}">编辑已入库任务</button>`:`<button class="btn-default" type="button" data-preset-action="apply" data-job-type="${t.job_type}">载入到新增表单</button>`}
              </div>
            </article>
          `}).join("")}
      </div>
    </div>
  `,e.querySelectorAll("button[data-preset-action]").forEach(t=>{t.addEventListener("click",async()=>{const n=g.find(o=>o.job_type===t.dataset.jobType);if(!n)return;if(t.dataset.presetAction==="apply"){T({name:n.name,job_type:n.job_type,cron_expression:n.cron_expression,is_enabled:n.is_enabled,description:n.description}),b(`已载入 ${n.name} 预置配置`);return}const i=t.dataset.jobId;if(!i)return;let d=s.jobs.find(o=>o.id===i);if(!d)try{d=await v(`/api/scheduler-admin/jobs/${i}`)}catch(o){b(o.message,"error");return}T(d),b(`已打开 ${d.name} 配置`)})})}function M(){const e=w[document.getElementById("scheduler-type").value],a=document.getElementById("scheduler-type-note");if(!e){a.textContent="注释：选择任务类型后，这里会展示后台函数用途。";return}a.innerHTML=`注释：<strong>${l(e.label)}</strong> 会调用 <code>${l(e.function_name)}</code>，主要用于 ${l(e.description)}`}function T(e=null){var a;s.editingId=(e==null?void 0:e.id)||"",document.getElementById("scheduler-form-card").classList.remove("is-hidden"),document.getElementById("scheduler-form-title").textContent=e?"编辑任务":"新增任务",document.getElementById("scheduler-name").value=(e==null?void 0:e.name)||"",document.getElementById("scheduler-type").value=(e==null?void 0:e.job_type)||((a=f[0])==null?void 0:a.key)||"",document.getElementById("scheduler-cron").value=(e==null?void 0:e.cron_expression)||"0 16 * * *",document.getElementById("scheduler-enabled").value=String((e==null?void 0:e.is_enabled)??!0),document.getElementById("scheduler-description").value=(e==null?void 0:e.description)||"",M(),document.getElementById("scheduler-form-card").scrollIntoView({behavior:"smooth",block:"start"})}function j(){s.editingId="",document.getElementById("scheduler-form-card").classList.add("is-hidden")}function se(){return s.jobs.filter(e=>{const a=s.keyword?e.name.includes(s.keyword):!0,t=s.type?e.job_type===s.type:!0,n=s.status?s.status==="enabled"?e.is_enabled:!e.is_enabled:!0;return a&&t&&n})}function O(){const e=se(),a=document.getElementById("scheduler-table-wrap");if(!e.length){a.innerHTML='<div class="empty-state">没有匹配当前条件的定时任务。</div>';return}a.innerHTML=`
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
        ${e.map(t=>{const n=w[t.job_type]||{};return`
            <tr>
              <td><strong>${l(t.name)}</strong><span class="cell-subtle">${l(t.description||"未填写任务描述")}</span></td>
              <td><strong>${l(n.label||t.job_type)}</strong><code class="code-pill">${l(n.function_name||t.job_type)}</code><span class="cell-subtle">${l(n.description||"通过调度器执行对应后台逻辑。")}</span></td>
              <td><code class="code-pill">${l(t.cron_expression)}</code></td>
              <td><span class="status-badge ${t.is_enabled?"on":"off"}">${t.is_enabled?"启用":"停用"}</span></td>
              <td><strong>${F(t.last_run_at)}</strong><span class="cell-subtle">${l(t.last_run_message||"暂无执行记录")}</span></td>
              <td>
                <div class="row-actions">
                  <button class="action-link" data-action="edit" data-id="${t.id}" type="button">编辑</button>
                  <button class="action-link" data-action="run" data-id="${t.id}" type="button">执行</button>
                  <button class="action-link" data-action="toggle" data-id="${t.id}" type="button">${t.is_enabled?"停用":"启用"}</button>
                  <button class="action-link danger" data-action="delete" data-id="${t.id}" type="button">删除</button>
                </div>
              </td>
            </tr>
          `}).join("")}
      </tbody>
    </table>
  `,a.querySelectorAll("button[data-action]").forEach(t=>{t.addEventListener("click",async()=>{const n=s.jobs.find(i=>i.id===t.dataset.id);if(n)try{if(t.dataset.action==="edit"){T(n);return}if(t.dataset.action==="run"&&await $(`/api/scheduler-admin/jobs/${n.id}/run`),t.dataset.action==="toggle"&&await $(`/api/scheduler-admin/jobs/${n.id}/toggle`),t.dataset.action==="delete"){if(!confirm("确定删除这条任务吗？"))return;await V(`/api/scheduler-admin/jobs/${n.id}`)}b("任务操作已完成"),await S(),L(),await E()}catch(i){b(i.message,"error")}})})}async function E(){s.jobs=await v("/api/scheduler-admin/jobs"),O()}async function ce(){await J(),await S(),L(),oe(),document.getElementById("scheduler-type").addEventListener("change",M),M(),document.getElementById("scheduler-search").addEventListener("click",()=>{s.keyword=document.getElementById("scheduler-keyword").value.trim(),s.type=document.getElementById("scheduler-type-filter").value,s.status=document.getElementById("scheduler-status-filter").value,O()}),document.getElementById("scheduler-reset").addEventListener("click",()=>{s.keyword="",s.type="",s.status="",document.getElementById("scheduler-keyword").value="",document.getElementById("scheduler-type-filter").value="",document.getElementById("scheduler-status-filter").value="",O()}),document.getElementById("scheduler-create").addEventListener("click",()=>T()),document.getElementById("scheduler-bootstrap").addEventListener("click",async()=>{try{const e=await $("/api/scheduler-admin/job-presets/bootstrap"),a=(e.created_names||[]).slice(0,3).join("、"),t=e.created?`已导入 ${e.created} 条预置任务${a?`：${a}`:""}`:"所有预置任务都已存在";b(t),await S(),L(),await E()}catch(e){b(e.message,"error")}}),document.getElementById("scheduler-refresh").addEventListener("click",async()=>E()),document.getElementById("scheduler-cancel").addEventListener("click",()=>j()),document.getElementById("scheduler-form").addEventListener("submit",async e=>{e.preventDefault();const a={name:document.getElementById("scheduler-name").value.trim(),job_type:document.getElementById("scheduler-type").value,cron_expression:document.getElementById("scheduler-cron").value.trim(),is_enabled:document.getElementById("scheduler-enabled").value==="true",description:document.getElementById("scheduler-description").value.trim()||null};try{s.editingId?await N(`/api/scheduler-admin/jobs/${s.editingId}`,a):await $("/api/scheduler-admin/jobs",a),b("任务保存成功"),j(),await S(),L(),await E()}catch(t){b(t.message,"error")}}),await E()}function ue(e){const a=D(e);return`
    ${C(e.name,e.description||`当前页面用于维护 ${e.key} 表数据。`,"这一页按 RuoYi 的“查询条件 + 操作按钮 + 结果表格”布局整理。",[e.key,e.editable===!1?"只读表":"可维护"])}
    <section class="card card-query">
      <div class="panel-title">查询条件</div>
      <div class="query-grid">
        <div class="form-group"><label>关键字</label><input id="table-keyword" type="text" value="${l(a.keyword)}" placeholder="模糊搜索常用字段" /></div>
        <div class="form-group"><label>筛选字段</label><select id="table-filter-field"><option value="">不按字段筛选</option>${e.columns.map(t=>`<option value="${t.name}" ${a.filterField===t.name?"selected":""}>${l(t.name)}</option>`).join("")}</select></div>
        <div id="table-filter-operator-slot"></div>
        <div id="table-filter-value-slot"></div>
        <div class="form-group"><label>排序字段</label><select id="table-sort"><option value="">默认排序</option>${e.columns.map(t=>`<option value="${t.name}" ${a.sort===t.name?"selected":""}>${l(t.name)}</option>`).join("")}</select></div>
        <div class="form-group"><label>排序方向</label><select id="table-order"><option value="desc" ${a.order==="desc"?"selected":""}>倒序</option><option value="asc" ${a.order==="asc"?"selected":""}>正序</option></select></div>
        <div class="form-group"><label>每页条数</label><select id="table-page-size">${[20,50,100].map(t=>`<option value="${t}" ${a.pageSize===t?"selected":""}>${t}</option>`).join("")}</select></div>
        <div class="query-actions"><button id="table-search" class="btn-primary" type="button">查询</button><button id="table-reset" class="btn-default" type="button">重置</button></div>
      </div>
      <div class="inline-note">注释：字段筛选会走服务端接口，所以不是只筛当前页。</div>
    </section>
    <section class="card card-table">
      <div class="toolbar">
        <div class="toolbar-left">${e.editable===!1?"":'<button id="table-create" class="btn-primary" type="button">新增记录</button>'}<button id="table-refresh" class="btn-default" type="button">刷新列表</button></div>
        <div class="toolbar-right">共 <span id="table-total">0</span> 条记录</div>
      </div>
      <div class="table-wrap"><div id="table-wrap"></div></div>
      <div id="table-pager" class="pager"></div>
    </section>
  `}function R(e,a){var o;const t=Q(e,a.filterField),n=(t==null?void 0:t.kind)||"string",i=t?W(n):[];i.some(r=>r.value===a.filterOperator)||(a.filterOperator=((o=i[0])==null?void 0:o.value)||"contains"),document.getElementById("table-filter-operator-slot").innerHTML=`
    <div class="form-group">
      <label>筛选方式</label>
      <select id="table-filter-operator" ${t?"":"disabled"}>
        ${i.length?i.map(r=>`<option value="${r.value}" ${a.filterOperator===r.value?"selected":""}>${l(r.label)}</option>`).join(""):'<option value="">先选择字段</option>'}
      </select>
    </div>
  `;let d=`<input id="table-filter-value" type="text" value="${l(a.filterValue)}" placeholder="输入筛选值" ${t?"":"disabled"} />`;(t==null?void 0:t.kind)==="boolean"?d=`<select id="table-filter-value"><option value="">全部</option><option value="true" ${String(a.filterValue)==="true"?"selected":""}>启用 / 是</option><option value="false" ${String(a.filterValue)==="false"?"selected":""}>停用 / 否</option></select>`:(t==null?void 0:t.kind)==="integer"||(t==null?void 0:t.kind)==="float"?d=`<input id="table-filter-value" type="number" value="${l(a.filterValue)}" placeholder="输入数值" />`:(t==null?void 0:t.kind)==="date"?d=`<input id="table-filter-value" type="date" value="${l(a.filterValue)}" />`:(t==null?void 0:t.kind)==="datetime"&&(d=`<input id="table-filter-value" type="datetime-local" value="${l(a.filterValue)}" />`),document.getElementById("table-filter-value-slot").innerHTML=`
    <div class="form-group">
      <label>筛选值</label>
      ${d}
    </div>
  `,document.getElementById("table-filter-field").addEventListener("change",()=>{a.filterField=document.getElementById("table-filter-field").value,a.filterValue="",R(e,a)})}function pe(e){const a=e.columns.filter(t=>t.primary_key||!["json"].includes(t.kind));return(a.length?a:e.columns).slice(0,10)}function be(e,a){return e==null||e===""?"—":a==="boolean"?e?"是 / 启用":"否 / 停用":a==="datetime"?F(e):typeof e=="object"?JSON.stringify(e).slice(0,60):a==="text"?String(e):String(e).slice(0,60)}function me(e,a){const t=document.getElementById("table-wrap");if(!a.items.length){t.innerHTML='<div class="empty-state">没有匹配当前条件的数据。</div>';return}const n=pe(e),i=e.primary_keys[0];t.innerHTML=`
    <table class="data-table">
      <thead>
        <tr>
          ${n.map(d=>`<th>${l(d.name)}</th>`).join("")}
          ${e.editable===!1?"":"<th>操作</th>"}
        </tr>
      </thead>
      <tbody>
        ${a.items.map(d=>`
          <tr>
            ${n.map(o=>{const r=be(d[o.name],o.kind);return o.kind==="text"?`<td><pre class="text-cell">${l(r)}</pre></td>`:`<td>${l(r)}</td>`}).join("")}
            ${e.editable===!1?"":`<td><div class="row-actions"><button class="action-link" data-action="edit" data-id="${d[i]}" type="button">编辑</button><button class="action-link danger" data-action="delete" data-id="${d[i]}" type="button">删除</button></div></td>`}
          </tr>
        `).join("")}
      </tbody>
    </table>
  `,t.querySelectorAll("button[data-action]").forEach(d=>{d.addEventListener("click",async()=>{if(d.dataset.action==="edit"){location.hash=`table/${e.key}/edit/${d.dataset.id}`;return}if(confirm("确定删除这条记录吗？"))try{await V(`/api/admin/${e.key}/${d.dataset.id}`),b("记录删除成功"),await k(e,a)}catch(o){b(o.message,"error")}})})}function fe(e,a){const t=Math.max(1,Math.ceil(a.total/a.pageSize)),n=document.getElementById("table-pager");n.innerHTML=`
    <button class="btn-default" type="button" ${a.page<=1?"disabled":""} data-page="${a.page-1}">上一页</button>
    <span class="pager-info">第 ${a.page} / ${t} 页</span>
    <button class="btn-default" type="button" ${a.page>=t?"disabled":""} data-page="${a.page+1}">下一页</button>
  `,n.querySelectorAll("button[data-page]").forEach(i=>{i.addEventListener("click",async()=>{a.page=parseInt(i.dataset.page,10),await k(e,a)})})}async function k(e,a){const t=await v(`/api/admin/${e.key}${U({page:a.page,page_size:a.pageSize,keyword:a.keyword,filter_field:a.filterField,filter_operator:a.filterOperator,filter_value:a.filterValue,sort:a.sort,order:a.order})}`);a.total=t.total,a.items=t.items,document.getElementById("table-total").textContent=String(a.total),me(e,a),fe(e,a)}function q(e){location.hash=`table/${e}`}async function ve(e){const a=D(e);R(e,a),document.getElementById("table-search").addEventListener("click",async()=>{var n,i;a.keyword=document.getElementById("table-keyword").value.trim(),a.filterField=document.getElementById("table-filter-field").value,a.filterOperator=((n=document.getElementById("table-filter-operator"))==null?void 0:n.value)||"contains",a.filterValue=((i=document.getElementById("table-filter-value"))==null?void 0:i.value)||"",a.sort=document.getElementById("table-sort").value,a.order=document.getElementById("table-order").value,a.pageSize=parseInt(document.getElementById("table-page-size").value,10),a.page=1,await k(e,a)}),document.getElementById("table-reset").addEventListener("click",async()=>{B.delete(e.key),await I()}),document.getElementById("table-refresh").addEventListener("click",async()=>{await k(e,a)});const t=document.getElementById("table-create");t&&t.addEventListener("click",()=>{location.hash=`table/${e.key}/new`}),await k(e,a)}function H(e,a){return`
    ${C(`${a?"编辑":"新增"} ${e.name}`,e.description||`维护 ${e.key} 表中的单条记录。`,"表单页参考 RuoYi 的新增 / 编辑页，重点突出基础字段、说明和操作按钮。",[e.key,a?"编辑模式":"新增模式"])}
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
  `}async function P(e,a){const t=!!a,n=new Set(e.primary_keys),i=e.columns.filter(r=>!["created_at","updated_at"].includes(r.name)),d=document.getElementById("table-form-fields");if(d.innerHTML=i.map(r=>{const m=t&&n.has(r.name)?"disabled":"",c=r.nullable===!1&&!n.has(r.name)?"required":"";if(r.kind==="boolean")return`<div class="form-group"><label>${l(r.name)}</label><label class="checkbox-field"><input id="field-${r.name}" type="checkbox" ${m} /><span>是 / 启用</span></label></div>`;if(r.kind==="json"||r.kind==="text")return`<div class="form-group full-span"><label>${l(r.name)}${n.has(r.name)?' <span class="optional">主键</span>':""}</label><textarea id="field-${r.name}" rows="${r.kind==="text"?15:5}" ${m} ${c} placeholder="${r.kind==="json"?"请输入合法 JSON 文本":""}"></textarea></div>`;const u=r.kind==="date"?"date":r.kind==="datetime"?"datetime-local":r.kind==="integer"||r.kind==="float"?"number":"text";return`<div class="form-group"><label>${l(r.name)}${n.has(r.name)?' <span class="optional">主键</span>':""}</label><input id="field-${r.name}" type="${u}" ${m} ${c} /></div>`}).join(""),t){const r=await v(`/api/admin/${e.key}/${a}`);i.forEach(m=>{const c=document.getElementById(`field-${m.name}`);if(!c)return;const u=r[m.name];m.kind==="boolean"?c.checked=!!u:u!=null&&(typeof u=="object"?c.value=JSON.stringify(u,null,2):m.kind==="date"?c.value=G(u):m.kind==="datetime"?c.value=K(u):c.value=String(u))})}const o=()=>q(e.key);document.getElementById("table-form-cancel-top").addEventListener("click",o),document.getElementById("table-form-cancel").addEventListener("click",o),document.getElementById("table-form").addEventListener("submit",async r=>{r.preventDefault();const m={};i.forEach(c=>{const u=document.getElementById(`field-${c.name}`);u&&(c.kind==="boolean"?m[c.name]=u.checked:m[c.name]=u.value.trim()===""?null:u.value.trim())});try{t?await N(`/api/admin/${e.key}/${a}`,m):await $(`/api/admin/${e.key}`,m),b("保存成功"),q(e.key)}catch(c){b(c.message,"error")}})}async function ye(){await ee();const e=document.getElementById("page-root"),a=document.getElementById("topbar-title");if(ie(""),p.page==="sync"){a.textContent="数据同步",e.innerHTML=le(),de();return}if(p.page==="scheduler"){a.textContent="定时任务",await J(),e.innerHTML=re(),await ce();return}if(p.page!=="table"){location.hash="#sync";return}const t=_[p.table];if(!t){a.textContent="表不存在",e.innerHTML='<div class="empty-state">没有找到这个表，请从左侧重新选择。</div>';return}if(a.textContent=t.name,p.action==="new"){e.innerHTML=H(t,!1),await P(t,"");return}if(p.action==="edit"&&p.id){e.innerHTML=H(t,!0),await P(t,p.id);return}e.innerHTML=ue(t),await ve(t)}async function I(){Y();const e=document.getElementById("app");if(!h){e.innerHTML=X(),Z();return}e.innerHTML=ae(),ne(),await ye()}window.addEventListener("hashchange",()=>I());I();
