<script setup>
import { formatCurrency, formatPercent, signClass } from "../utils/format";

defineProps({
  holdings: { type: Array, default: () => [] }
});

defineEmits(["edit", "delete"]);
</script>

<template>
  <div class="table-wrap">
    <table class="holdings-table">
      <thead>
        <tr>
          <th>股票</th>
          <th>市场</th>
          <th>数量</th>
          <th>成本</th>
          <th>现价</th>
          <th>今日盈亏</th>
          <th>累计盈亏</th>
          <th>仓位</th>
          <th>操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="holding in holdings" :key="holding.id">
          <td>
            <strong>{{ holding.name }}</strong>
            <small>{{ holding.symbol }}</small>
          </td>
          <td>{{ holding.market }}</td>
          <td>{{ holding.quantity }}</td>
          <td>{{ formatCurrency(holding.cost_price) }}</td>
          <td>{{ formatCurrency(holding.current_price) }}</td>
          <td :class="signClass(holding.daily_pnl)">{{ formatCurrency(holding.daily_pnl) }}</td>
          <td :class="signClass(holding.total_pnl)">{{ formatCurrency(holding.total_pnl) }}</td>
          <td>{{ formatPercent(holding.position_ratio) }}</td>
          <td class="table-actions">
            <button class="btn btn-text" type="button" @click="$emit('edit', holding)">编辑</button>
            <button class="btn btn-text danger" type="button" @click="$emit('delete', holding)">删除</button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

