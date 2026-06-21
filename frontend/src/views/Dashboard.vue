<template>
  <div>
    <!-- 全国大数据概览 -->
    <div class="big-data-section">
      <div class="stats-grid-lg">
        <div class="stat-card-lg">
          <div class="stat-icon-w" style="background:#e6f4ff;color:#1677ff"><i class="fas fa-book"></i></div>
          <div class="stat-value">{{ fmtNum(nationalStats.total_books) }}</div>
          <div class="stat-label">全国图书种类</div>
          <div class="stat-change up"><i class="fas fa-database"></i> 覆盖所有门店</div>
        </div>
        <div class="stat-card-lg">
          <div class="stat-icon-w" style="background:#f6ffed;color:#52c41a"><i class="fas fa-boxes"></i></div>
          <div class="stat-value">{{ fmtNum(nationalStats.total_stock) }}</div>
          <div class="stat-label">全国库存总量</div>
          <div class="stat-change up"><i class="fas fa-store"></i> {{ fmtNum(nationalStats.store_count) }} 个门店</div>
        </div>
        <div class="stat-card-lg">
          <div class="stat-icon-w" style="background:#fff7e6;color:#fa8c16"><i class="fas fa-store-alt"></i></div>
          <div class="stat-value">{{ fmtNum(nationalStats.store_count) }}</div>
          <div class="stat-label">连锁门店数</div>
          <div class="stat-change up"><i class="fas fa-globe"></i> 覆盖多区域</div>
        </div>
        <div class="stat-card-lg">
          <div class="stat-icon-w" style="background:#f9f0ff;color:#722ed1"><i class="fas fa-yen-sign"></i></div>
          <div class="stat-value">{{ fmtMoney(nationalStats.total_sales) }}</div>
          <div class="stat-label">全国总销售额</div>
          <div class="stat-change up"><i class="fas fa-chart-line"></i> 累计数据</div>
        </div>
        <div class="stat-card-lg">
          <div class="stat-icon-w" style="background:#fff0f6;color:#eb2f96"><i class="fas fa-tags"></i></div>
          <div class="stat-value">{{ fmtNum(categories.length) }}</div>
          <div class="stat-label">图书分类数</div>
          <div class="stat-change up"><i class="fas fa-layer-group"></i> 多级分类</div>
        </div>
        <div class="stat-card-lg">
          <div class="stat-icon-w" style="background:#e6fffb;color:#13c2c2"><i class="fas fa-sync-alt"></i></div>
          <div class="stat-value">{{ fmtNum(nationalStats.low_stock_books || 0) }}</div>
          <div class="stat-label">低库存预警</div>
          <div v-if="(nationalStats.low_stock_books||0) > 0" class="stat-change down"><i class="fas fa-exclamation-triangle"></i> 需补货</div>
          <div v-else class="stat-change up"><i class="fas fa-check-circle"></i> 库存健康</div>
        </div>
      </div>
    </div>

    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px">
      <!-- 按大区分布 -->
      <div class="region-chart">
        <div class="chart-header">
          <h4><i class="fas fa-globe-asia" style="color:#1677ff;margin-right:6px"></i>图书按大区分布</h4>
          <div class="dim-selector">
            <button class="dim-btn" :class="{active:distDim==='area'}" @click="distDim='area';loadDist()">大区</button>
            <button class="dim-btn" :class="{active:distDim==='province'}" @click="distDim='province';loadDist()">省份</button>
          </div>
        </div>
        <div v-if="distData.length===0" class="empty-state" style="padding:30px"><i class="fas fa-chart-bar"></i><p>暂无分布数据</p></div>
        <div v-for="d in distData" :key="d.name" class="chart-row">
          <span class="row-label">{{ d.name }}</span>
          <div class="row-bar">
            <div class="row-fill" :style="{width: barPct(d.books,distMax)+'%', background: getColor(d.name)}"></div>
          </div>
          <span class="row-value">{{ fmtNum(d.books) }} 种</span>
        </div>
      </div>
      <!-- 库存分布 -->
      <div class="region-chart">
        <div class="chart-header">
          <h4><i class="fas fa-warehouse" style="color:#52c41a;margin-right:6px"></i>库存按大区分布</h4>
        </div>
        <div v-if="stockDist.length===0" class="empty-state" style="padding:30px"><i class="fas fa-chart-bar"></i><p>暂无分布数据</p></div>
        <div v-for="d in stockDist" :key="d.name" class="chart-row">
          <span class="row-label">{{ d.name }}</span>
          <div class="row-bar">
            <div class="row-fill" :style="{width: barPct(d.stock,stockMax)+'%', background: '#52c41a'}"></div>
          </div>
          <span class="row-value">{{ fmtNum(d.stock) }}</span>
        </div>
      </div>
    </div>

    <div class="big-data-section">
      <div class="section-title"><i class="fas fa-chart-simple" style="color:#fa8c16"></i>全国图书信息检索</div>
      <div class="region-chart">
        <div class="chart-header">
          <div class="search-input-group">
            <input v-model="bkSearch" placeholder="ISBN/书名/作者" @keyup.enter="searchBooks(1)" style="width:260px">
            <button @click="searchBooks(1)"><i class="fas fa-search"></i></button>
          </div>
          <div>
            <select v-model="bkDim" @change="searchBooks(1)" style="width:120px;margin-left:8px">
              <option value="area">按大区</option>
              <option value="province">按省份</option>
            </select>
            <input v-model="bkRegion" placeholder="区域名称" @keyup.enter="searchBooks(1)" style="width:120px;margin-left:8px">
          </div>
        </div>
        <div class="table-container" style="box-shadow:none;padding:0">
          <table class="data-table">
            <thead><tr><th>ISBN</th><th>书名</th><th>作者</th><th>出版社</th><th>分类</th><th>定价</th><th>库存</th></tr></thead>
            <tbody>
              <tr v-for="b in bkList" :key="b.isbn">
                <td style="font-size:12px;font-family:monospace">{{ b.isbn }}</td>
                <td><strong>{{ b.book_name }}</strong></td>
                <td>{{ b.author }}</td>
                <td>{{ b.publisher_name }}</td>
                <td>{{ b.category_name }}</td>
                <td>{{ fmtMoney(b.price) }}</td>
                <td><span :class="b.total_stock > 5 ? 'badge badge-success' : b.total_stock > 0 ? 'badge badge-warning' : 'badge badge-error'">{{ b.total_stock ?? 0 }}</span></td>
              </tr>
              <tr v-if="bkList.length===0"><td colspan="7" class="empty-state"><i class="fas fa-book"></i><p>输入关键词搜索全国图书</p></td></tr>
            </tbody>
          </table>
        </div>
        <div class="pagination" v-if="bkTotal > bkPerPage">
          <button :disabled="bkPage<=1" @click="searchBooks(bkPage-1)"><i class="fas fa-chevron-left"></i></button>
          <span class="page-info">第 {{ bkPage }} / {{ bkTotalPages }} 页 (共 {{ bkTotal }} 条)</span>
          <button :disabled="bkPage>=bkTotalPages" @click="searchBooks(bkPage+1)"><i class="fas fa-chevron-right"></i></button>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import { getNationalDashboard, getNationalBookStats, getNationalBooks, getCategories } from '../api'

const nationalStats = ref({})
const categories = ref([])
const distData = ref([])
const stockDist = ref([])
const distDim = ref('area')
const distMax = ref(0)
const stockMax = ref(0)

const bkSearch = ref('')
const bkDim = ref('area')
const bkRegion = ref('')
const bkList = ref([])
const bkPage = ref(1)
const bkTotal = ref(0)
const bkPerPage = ref(10)
const bkTotalPages = computed(() => Math.ceil(bkTotal.value / bkPerPage.value) || 1)

const colorMap = {
  '华北':'#1677ff','华东':'#52c41a','华南':'#eb2f96','华中':'#fa8c16','西南':'#722ed1','西北':'#13c2c2','东北':'#faad14','港澳台':'#ff4d4f'
}
function getColor(name) {
  const key = Object.keys(colorMap).find(k => name.includes(k))
  return key ? colorMap[key] : '#1890ff'
}
function fmtNum(v) { return v === undefined || v === null ? '-' : Number(v).toLocaleString() }
function fmtMoney(v) { return v === undefined || v === null ? '-' : '¥' + Number(v).toLocaleString('zh-CN', {minimumFractionDigits:2}) }
function barPct(val, max) { return max && val ? Math.max(2, (val/max)*100) : 2 }

async function loadDashboard() {
  try {
    const res = await getNationalDashboard()
    if (res.success) nationalStats.value = res.data
  } catch (e) { console.error(e) }
}
async function loadDist() {
  try {
    const res = await getNationalBookStats(distDim.value)
    if (res.success) {
      const data = res.data || []
      distData.value = data
      distMax.value = Math.max(...data.map(d => d.books || 0), 1)
      stockDist.value = data
      stockMax.value = Math.max(...data.map(d => d.stock || 0), 1)
    }
  } catch (e) { console.error(e) }
}
async function searchBooks(p) {
  bkPage.value = p
  try {
    const params = { page: p, per_page: bkPerPage.value }
    if (bkSearch.value) params.search = bkSearch.value
    if (bkRegion.value) params.region_name = bkRegion.value
    if (bkDim.value) params.dim = bkDim.value
    const res = await getNationalBooks(params)
    if (res.success) { bkList.value = res.data || []; bkTotal.value = res.pagination?.total || 0 }
  } catch (e) { console.error(e) }
}

onMounted(async () => {
  try { const cr = await getCategories(); if (cr.success) categories.value = cr.data || [] } catch(e) {}
  await Promise.all([loadDashboard(), loadDist()])
  searchBooks(1)
})
</script>
