<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { cryptoApi } from "../api";
import EmptyState from "../components/EmptyState.vue";
import { formatCurrency, formatPercent, formatPercentNumber, signClass } from "../utils/format";

const loading = ref(true);
const error = ref("");
const holdings = ref([]);
const summary = ref({ total_market_value_usd: 0, total_cost_usd: 0, total_pnl_usd: 0, total_pnl_pct: 0 });

const searchKeyword = ref("");
const searching = ref(false);
const searchResults = ref([]);
const showSearchDropdown = ref(false);

const modalOpen = ref(false);
const modalMode = ref("create"); // create | edit
const editingHolding = ref(null);
const form = ref({ coingecko_id: "", symbol: "", name: "", amount: "", avg_cost_usd: "", remark: "" });
const saving = ref(false);
const formError = ref("");

async function loadHoldings() {
  loading.value = true;
  error.value = "";
  try {
    const res = await cryptoApi.listHoldings();
    if (res.success) {
      holdings.value = res.data.holdings || [];
      summary.value = res.data.summary || { total_market_value_usd: 0, total_cost_usd: 0, total_pnl_usd: 0, total_pnl_pct: 0 };
    } else {
      error.value = res.message || "加载失败";
    }
  } catch (err) {
    error.value = err.message || "加载持仓失败";
  } finally {
    loading.value = false;
  }
}

async function doSearch() {
  const kw = searchKeyword.value.trim();
  if (!kw) {
    searchResults.value = [];
    showSearchDropdown.value = false;
    return;
  }
  searching.value = true;
  try {
    const res = await cryptoApi.searchAssets(kw);
    if (res.success) {
      searchResults.value = res.data || [];
      showSearchDropdown.value = true;
    }
  } catch (err) {
    searchResults.value = [];
  } finally {
    searching.value = false;
  }
}

let searchTimer = null;
watch(searchKeyword, () => {
  if (searchTimer) clearTimeout(searchTimer);
  searchTimer = setTimeout(doSearch, 300);
});

function selectAsset(asset) {
  form.value.coingecko_id = asset.coingecko_id;
  form.value.symbol = asset.symbol;
  form.value.name = asset.name;
  searchKeyword.value = `${asset.symbol} - ${asset.name}`;
  showSearchDropdown.value = false;
  modalOpen.value = true;
}

function openCreateModal() {
  modalMode.value = "create";
  editingHolding.value = null;
  form.value = { coingecko_id: "", symbol: "", name: "", amount: "", avg_cost_usd: "", remark: "" };
  searchKeyword.value = "";
  formError.value = "";
  modalOpen.value = true;
}

function openEditModal(item) {
  modalMode.value = "edit";
  editingHolding.value = item;
  form.value = {
    coingecko_id: item.coingecko_id,
    symbol: item.symbol,
    name: item.name,
    amount: String(item.amount),
    avg_cost_usd: String(item.avg_cost_usd),
    remark: item.remark || "",
  };
  searchKeyword.value = `${item.symbol} - ${item.name}`;
  formError.value = "";
  modalOpen.value = true;
}

async function saveHolding() {
  formError.value = "";
  const amount = parseFloat(form.value.amount);
  const cost = parseFloat(form.value.avg_cost_usd);
  if (!form.value.coingecko_id) {
    formError.value = "请先选择币种";
    return;
  }
  if (!amount || amount <= 0) {
    formError.value = "持仓数量必须大于 0";
    return;
  }
  if (!cost || cost <= 0) {
    formError.value = "成本价必须大于 0";
    return;
  }

  saving.value = true;
  try {
    if (modalMode.value === "create") {
      await cryptoApi.createHolding({
        coingecko_id: form.value.coingecko_id,
        amount,
        avg_cost_usd: cost,
        remark: form.value.remark || undefined,
      });
    } else {
      await cryptoApi.updateHolding(editingHolding.value.id, {
        amount,
        avg_cost_usd: cost,
        remark: form.value.remark || undefined,
      });
    }
    modalOpen.value = false;
    await loadHoldings();
  } catch (err) {
    formError.value = err.message || "保存失败";
  } finally {
    saving.value = false;
  }
}

async function removeHolding(item) {
  if (!window.confirm(`确认删除 ${item.name}(${item.symbol}) 的持仓吗？`)) return;
  try {
    await cryptoApi.deleteHolding(item.id);
    await loadHoldings();
  } catch (err) {
    window.alert(err.message || "删除失败");
  }
}

const totalPnlClass = computed(() => signClass(summary.value.total_pnl_usd));

onMounted(loadHoldings);
</script>

<template>
  <div class="page-stack">
    <div v-if="error" class="inline-banner">{{ error }}</div>

    <section class="page-hero">
      <div>
        <p class="page-eyebrow">Crypto Portfolio</p>
        <h1>加密货币持仓</h1>
        <div class="hero-metrics">
          <div class="hero-metric">
            <span class="hero-metric-label">总市值</span>
            <span class="hero-metric-value">{{ formatCurrency(summary.total_market_value_usd, "USD") }}</span>
          </div>
          <div class="hero-metric">
            <span class="hero-metric-label">总成本</span>
            <span class="hero-metric-value">{{ formatCurrency(summary.total_cost_usd, "USD") }}</span>
          </div>
          <div class="hero-metric">
            <span class="hero-metric-label">浮动盈亏</span>
            <span class="hero-metric-value" :class="totalPnlClass">
              {{ formatCurrency(summary.total_pnl_usd, "USD") }}（{{ formatPercent(summary.total_pnl_pct / 100) }}）
            </span>
          </div>
        </div>
      </div>
      <div class="hero-actions">
        <button class="primary-btn" type="button" @click="openCreateModal">新增持仓</button>
      </div>
    </section>

    <div v-if="loading" class="workspace-placeholder">
      <h3>正在加载加密货币持仓</h3>
      <p>实时价格从 CoinGecko 获取中...</p>
    </div>

    <template v-else>
      <section class="panel" v-if="holdings.length">
        <div class="panel-header">
          <div>
            <h2>持仓明细</h2>
            <p>24h 数据来自 CoinGecko 实时行情。</p>
          </div>
        </div>
        <div class="table-shell">
          <table class="data-table holding-table">
            <thead>
              <tr>
                <th>币种</th>
                <th>持仓数量</th>
                <th>成本价</th>
                <th>当前价格</th>
                <th>24h 涨跌</th>
                <th>持仓市值</th>
                <th>成本市值</th>
                <th>浮动盈亏</th>
                <th>盈亏率</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in holdings" :key="item.id">
                <td>
                  <div class="stock-cell">
                    <div class="portfolio-card-title-row">
                      <img v-if="item.image_url" :src="item.image_url" class="coin-icon" alt="" />
                      <strong>{{ item.symbol }}</strong>
                    </div>
                    <p>{{ item.name }}</p>
                  </div>
                </td>
                <td>{{ item.amount }}</td>
                <td>${{ item.avg_cost_usd?.toLocaleString() }}</td>
                <td>${{ item.current_price_usd?.toLocaleString() }}</td>
                <td>
                  <span :class="signClass(item.change_24h_pct)">
                    {{ item.change_24h_pct != null ? formatPercent(item.change_24h_pct / 100) : "--" }}
                  </span>
                </td>
                <td>${{ item.market_value_usd?.toLocaleString() }}</td>
                <td>${{ item.cost_value_usd?.toLocaleString() }}</td>
                <td>
                  <span :class="signClass(item.pnl_usd)">
                    ${{ item.pnl_usd?.toLocaleString() }}
                  </span>
                </td>
                <td>
                  <span :class="signClass(item.pnl_pct)">
                    {{ item.pnl_pct != null ? formatPercent(item.pnl_pct / 100) : "--" }}
                  </span>
                </td>
                <td>
                  <div class="card-button-row compact">
                    <button class="ghost-btn small" type="button" @click="openEditModal(item)">编辑</button>
                    <button class="ghost-btn small" type="button" @click="removeHolding(item)">删除</button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <EmptyState
        v-else
        title="还没有加密货币持仓"
        body="点击右上角「新增持仓」，搜索并添加你的加密货币。"
      />
    </template>

    <!-- Modal -->
    <div v-if="modalOpen" class="modal-overlay" @click.self="modalOpen = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3>{{ modalMode === "create" ? "新增持仓" : "编辑持仓" }}</h3>
          <button class="ghost-btn small" type="button" @click="modalOpen = false">关闭</button>
        </div>

        <div v-if="modalMode === 'create'" class="form-group" style="position: relative">
          <label>搜索币种</label>
          <input
            v-model="searchKeyword"
            type="text"
            placeholder="输入 BTC、ETH、Solana..."
            autocomplete="off"
          />
          <div v-if="searching" class="search-loading">搜索中…</div>
          <div v-if="showSearchDropdown && searchResults.length" class="search-dropdown">
            <div
              v-for="asset in searchResults"
              :key="asset.coingecko_id"
              class="search-dropdown-item"
              @click="selectAsset(asset)"
            >
              <img v-if="asset.image_url" :src="asset.image_url" class="coin-icon-sm" alt="" />
              <div>
                <strong>{{ asset.symbol }}</strong>
                <span class="coin-name">{{ asset.name }}</span>
                <span v-if="asset.market_cap_rank" class="coin-rank">#{{ asset.market_cap_rank }}</span>
              </div>
            </div>
          </div>
          <div v-else-if="showSearchDropdown && searchKeyword.trim() && !searching" class="search-dropdown">
            <div class="search-dropdown-item">无结果</div>
          </div>
        </div>

        <div v-else class="form-group">
          <label>币种</label>
          <input :value="`${form.symbol} - ${form.name}`" type="text" disabled />
        </div>

        <div class="form-group">
          <label>持仓数量</label>
          <input v-model="form.amount" type="number" step="any" placeholder="0.5" />
        </div>

        <div class="form-group">
          <label>成本价 (USD)</label>
          <input v-model="form.avg_cost_usd" type="number" step="any" placeholder="60000" />
        </div>

        <div class="form-group">
          <label>备注</label>
          <input v-model="form.remark" type="text" placeholder="可选" />
        </div>

        <div v-if="formError" class="inline-banner">{{ formError }}</div>

        <div class="modal-footer">
          <button class="ghost-btn" type="button" @click="modalOpen = false">取消</button>
          <button class="primary-btn" type="button" :disabled="saving" @click="saveHolding">
            {{ saving ? "保存中..." : "保存" }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.coin-icon {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  margin-right: 6px;
  vertical-align: middle;
}
.coin-icon-sm {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  margin-right: 8px;
  vertical-align: middle;
}
.search-loading {
  font-size: 12px;
  color: #888;
  margin-top: 4px;
}
.search-dropdown {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
  max-height: 240px;
  overflow-y: auto;
  z-index: 100;
  margin-top: 4px;
}
.search-dropdown-item {
  display: flex;
  align-items: center;
  padding: 10px 12px;
  cursor: pointer;
  border-bottom: 1px solid #f3f4f6;
}
.search-dropdown-item:last-child {
  border-bottom: none;
}
.search-dropdown-item:hover {
  background: #f9fafb;
}
.coin-name {
  color: #6b7280;
  font-size: 12px;
  margin-left: 6px;
}
.coin-rank {
  color: #9ca3af;
  font-size: 11px;
  margin-left: auto;
  background: #f3f4f6;
  padding: 2px 6px;
  border-radius: 4px;
}
</style>
