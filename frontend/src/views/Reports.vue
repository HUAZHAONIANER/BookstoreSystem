<template>
  <div>
    <div class="page-header"><h2>统计报表</h2></div>
    <div class="reports-filter">
      <input v-model="startDate" type="date">
      <span style="margin:0 8px;color:#999">至</span>
      <input v-model="endDate" type="date">
      <button class="btn btn-sm btn-primary" @click="loadAll"><i class="fas fa-filter"></i> 查询</button>
    </div>

    <!-- 库存概览 -->
    <div class="report-section">
      <h3 class="section-title">库存概览</h3>
      <div class="stats-grid" style="grid-template-columns:repeat(auto-fit,minmax(150px,1fr))">
        <div class="stat-card" style="padding:16px"><div class="stat-icon blue"><i class="fas fa-book"></i></div><div class="stat-info"><h3>{{ inv.total_books ?? '-' }}</h3><p>图书总量</p></div></div>
        <div class="stat-card" style="padding:16px"><div class="stat-icon green"><i class="fas fa-boxes"></i></div><div class="stat-info"><h3>{{ inv.total_stock ?? '-' }}</h3><p>库存总量</p></div></div>
        <div class="stat-card" style="padding:16px"><div class="stat-icon orange"><i class="fas fa-exclamation-triangle"></i></div><div class="stat-info"><h3>{{ inv.low_stock_books ?? '-' }}</h3><p>库存不足</p></div></div>
        <div class="stat-card" style="padding:16px"><div class="stat-icon red"><i class="fas fa-times-circle"></i></div><div class="stat-info"><h3>{{ inv.out_of_stock_books ?? '-' }}</h3><p>缺货图书</p></div></div>
        <div class="stat-card" style="padding:16px"><div class="stat-icon purple"><i class="fas fa-yen-sign"></i></div><div class="stat-info"><h3>{{ formatMoney(inv.total_sales) }}</h3><p>总销售额</p></div></div>
      </div>
    </div>

    <!-- 每日销售趋势图表 -->
    <div class="report-section">
      <h3 class="section-title">每日销售趋势</h3>
      <div v-if="salesChartImg" class="chart-img-container">
        <img :src="salesChartImg" alt="销售趋势" style="width:100%;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,0.06)">
      </div>
      <div v-else class="empty-state"><i class="fas fa-chart-line"></i><p>暂无销售趋势数据</p></div>
    </div>

    <!-- 每日进货趋势图表 -->
    <div class="report-section">
      <h3 class="section-title">每日进货趋势</h3>
      <div v-if="purchasesChartImg" class="chart-img-container">
        <img :src="purchasesChartImg" alt="进货趋势" style="width:100%;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,0.06)">
      </div>
      <div v-else class="empty-state"><i class="fas fa-shopping-cart"></i><p>暂无进货趋势数据</p></div>
    </div>

    <!-- 图表网格：会员分布 + 供应商排名 -->
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px">
      <div class="report-section">
        <h3 class="section-title">会员等级分布</h3>
        <div v-if="membersChartImg" class="chart-img-container">
          <img :src="membersChartImg" alt="会员分布" style="width:100%;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,0.06)">
        </div>
        <div v-else class="empty-state"><i class="fas fa-users"></i><p>暂无会员数据</p></div>
      </div>
      <div class="report-section">
        <h3 class="section-title">供应商进货排名</h3>
        <div v-if="supplierChartImg" class="chart-img-container">
          <img :src="supplierChartImg" alt="供应商排名" style="width:100%;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,0.06)">
        </div>
        <div v-else class="empty-state"><i class="fas fa-truck"></i><p>暂无供应商数据</p></div>
      </div>
    </div>

    <!-- 会员消费排名 表格 -->
    <div class="report-section" v-if="topMembers.length > 0">
      <h3 class="section-title">会员消费排名 TOP 10</h3>
      <div class="table-container">
        <table class="data-table">
          <thead><tr><th>排名</th><th>会员姓名</th><th>等级</th><th>消费总额</th><th>积分</th></tr></thead>
          <tbody>
            <tr v-for="(m, i) in topMembers" :key="m.member_id">
              <td>{{ i + 1 }}</td>
              <td><strong>{{ m.member_name }}</strong></td>
              <td><span :class="'badge badge-' + (m.membership_level === 'gold' ? 'warning' : m.membership_level === 'silver' ? 'default' : 'info')">{{ m.membership_level }}</span></td>
              <td>{{ formatMoney(m.total_spent) }}</td>
              <td>{{ m.points ?? 0 }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getStatsInventory, getStatsMembers } from '../api'
import api from '../api'

const startDate = ref(getDate(-30))
const endDate = ref(getDate(0))
const inv = ref({})
const salesChartImg = ref('')
const purchasesChartImg = ref('')
const membersChartImg = ref('')
const supplierChartImg = ref('')
const topMembers = ref([])

function getDate(d) { const x = new Date(); x.setDate(x.getDate() + d); return x.toISOString().slice(0,10) }
function formatMoney(v) { if (!v && v !== 0) return '-'; return '¥' + Number(v).toFixed(2) }

async function loadAll() {
  try {
    const s = startDate.value
    const e = endDate.value

    const [i, m] = await Promise.all([
      getStatsInventory(),
      getStatsMembers({ start_date: s, end_date: e })
    ])
    if (i.success) inv.value = i.data
    if (m.success) {
      topMembers.value = m.data?.top_members || []
    }

    // Load charts
    const [salesR, purchR, membR, suppR] = await Promise.all([
      api.get('/charts/sales_trend', { params: { start_date: s, end_date: e } }),
      api.get('/charts/purchases_trend', { params: { start_date: s, end_date: e } }),
      api.get('/charts/members_level'),
      api.get('/charts/supplier_ranking')
    ])
    if (salesR.success && salesR.data?.image) salesChartImg.value = salesR.data.image
    if (purchR.success && purchR.data?.image) purchasesChartImg.value = purchR.data.image
    if (membR.success && membR.data?.image) membersChartImg.value = membR.data.image
    if (suppR.success && suppR.data?.image) supplierChartImg.value = suppR.data.image
  } catch (e) { console.error(e) }
}

onMounted(() => loadAll())
</script>