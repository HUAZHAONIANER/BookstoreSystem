<template>
  <div>
    <div class="page-header">
      <h2><i class="fas fa-globe" style="color:#1677ff;margin-right:8px"></i>全国图书资源库</h2>
      <span class="update-tag"><i class="fas fa-circle"></i> 实时数据</span>
    </div>
    <div class="filter-bar" style="flex-wrap:wrap">
      <div class="search-input-group">
        <input v-model="search" placeholder="搜索 ISBN / 书名 / 作者" @keyup.enter="loadData(1)" style="width:280px">
        <button @click="loadData(1)"><i class="fas fa-search"></i></button>
      </div>
      <select v-model="areaFilter" @change="loadData(1)">
        <option value="">全部大区</option>
        <option v-for="a in areas" :key="a.area_id || a.id" :value="a.area_name || a.name">{{ a.area_name || a.name }}</option>
      </select>
      <select v-model="provinceFilter" @change="loadData(1)">
        <option value="">全部省份</option>
        <option v-for="p in provinces" :key="p.province_id || p.id" :value="p.province_name || p.name">{{ p.province_name || p.name }}</option>
      </select>
      <select v-model="categoryFilter" @change="loadData(1)">
        <option value="">全部分类</option>
        <option v-for="c in categories" :key="c.category_id || c.id" :value="c.category_id || c.id">{{ c.category_name || c.name }}</option>
      </select>
      <button class="btn btn-sm btn-secondary" @click="resetFilters"><i class="fas fa-undo"></i> 重置</button>
      <span class="text-muted" style="font-size:12px">共 {{ fmtNum(total) }} 条记录</span>
    </div>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th>ISBN</th>
            <th>书名</th>
            <th>作者</th>
            <th>出版社</th>
            <th>分类</th>
            <th>定价</th>
            <th>全国库存</th>
            <th>覆盖门店</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="b in list" :key="b.isbn">
            <td style="font-size:12px;font-family:monospace">{{ b.isbn }}</td>
            <td><strong>{{ b.book_name }}</strong></td>
            <td>{{ b.author }}</td>
            <td>{{ b.publisher_name }}</td>
            <td><span class="badge badge-info">{{ b.category_name }}</span></td>
            <td>{{ fmtMoney(b.price) }}</td>
            <td>
              <span :class="(b.total_stock||0) > 50 ? 'badge badge-success' : (b.total_stock||0) > 10 ? 'badge badge-warning' : 'badge badge-error'">
                {{ b.total_stock ?? 0 }}
              </span>
            </td>
            <td>{{ b.store_count ?? b.stores ?? '-' }}</td>
            <td class="actions">
              <button class="btn btn-sm btn-secondary" @click="openDetail(b)" title="查看详情"><i class="fas fa-eye"></i></button>
            </td>
          </tr>
          <tr v-if="list.length === 0">
            <td colspan="9" class="empty-state" style="padding:60px 20px">
              <i class="fas fa-globe" style="font-size:40px;color:#ddd;margin-bottom:12px"></i>
              <p>暂无数据</p>
              <p style="font-size:12px;color:#bbb;margin-top:4px">请调整搜索条件或检查数据库连接</p>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="pagination">
      <button :disabled="page <= 1" @click="loadData(page - 1)"><i class="fas fa-chevron-left"></i></button>
      <span class="page-info">第 {{ page }} / {{ totalPages }} 页 (共 {{ fmtNum(total) }} 条)</span>
      <button :disabled="page >= totalPages" @click="loadData(page + 1)"><i class="fas fa-chevron-right"></i></button>
    </div>

    <!-- 图书详情弹窗 -->
    <div v-if="showDetail" class="modal-overlay" @click.self="showDetail=false">
      <div class="modal-content" style="width:680px">
        <div class="modal-header">
          <h3><i class="fas fa-book" style="margin-right:6px"></i>图书详情</h3>
          <button class="close-btn" @click="showDetail=false">&times;</button>
        </div>
        <div class="modal-body">
          <div class="book-meta">
            <div class="meta-item"><span class="meta-label">ISBN</span><span class="meta-value" style="font-family:monospace">{{ detail.isbn }}</span></div>
            <div class="meta-item"><span class="meta-label">书名</span><span class="meta-value">{{ detail.book_name }}</span></div>
            <div class="meta-item"><span class="meta-label">作者</span><span class="meta-value">{{ detail.author || '-' }}</span></div>
            <div class="meta-item"><span class="meta-label">出版社</span><span class="meta-value">{{ detail.publisher_name || '-' }}</span></div>
            <div class="meta-item"><span class="meta-label">分类</span><span class="meta-value">{{ detail.category_name || '-' }}</span></div>
            <div class="meta-item"><span class="meta-label">定价</span><span class="meta-value">{{ fmtMoney(detail.price) }}</span></div>
            <div class="meta-item"><span class="meta-label">全国库存</span><span class="meta-value">{{ detail.total_stock ?? '-' }}</span></div>
            <div class="meta-item"><span class="meta-label">覆盖门店</span><span class="meta-value">{{ detail.store_count ?? detail.stores ?? '-' }} 家</span></div>
          </div>

          <h4 style="font-size:14px;font-weight:600;margin-bottom:8px;color:#333">
            <i class="fas fa-store" style="color:#52c41a;margin-right:6px"></i>各门店库存分布
          </h4>
          <div v-if="distribList.length===0" class="empty-state" style="padding:20px"><p>暂无门店库存数据</p></div>
          <table v-else class="distrib-table">
            <thead>
              <tr><th>门店</th><th>区域</th><th>省份</th><th>库存量</th><th>状态</th></tr>
            </thead>
            <tbody>
              <tr v-for="d in distribList" :key="d.store_id || d.store_name">
                <td>{{ d.store_name }}</td>
                <td>{{ d.area_name || d.area || '-' }}</td>
                <td>{{ d.province_name || d.province || '-' }}</td>
                <td><strong>{{ d.stock ?? d.current_stock ?? 0 }}</strong></td>
                <td>
                  <span :class="(d.stock??d.current_stock??0) > 10 ? 'badge badge-success' : (d.stock??d.current_stock??0) > 0 ? 'badge badge-warning' : 'badge badge-error'">
                    {{ (d.stock || d.current_stock || 0) > 10 ? '充足' : (d.stock || d.current_stock || 0) > 0 ? '偏少' : '缺货' }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showDetail=false">关闭</button>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api, { getNationalBooks, getCategories, getAreas, getProvinces } from '../api'

const list = ref([])
const categories = ref([])
const areas = ref([])
const provinces = ref([])
const search = ref('')
const areaFilter = ref('')
const provinceFilter = ref('')
const categoryFilter = ref('')
const page = ref(1)
const total = ref(0)
const perPage = ref(20)
const totalPages = computed(() => Math.ceil(total.value / perPage.value) || 1)

const showDetail = ref(false)
const detail = ref({})
const distribList = ref([])

function fmtNum(v) { return v === undefined || v === null ? '-' : Number(v).toLocaleString() }
function fmtMoney(v) { return v === undefined || v === null ? '-' : '¥' + Number(v).toFixed(2) }

async function loadData(p) {
  page.value = p
  try {
    const params = { page: p, per_page: perPage.value }
    if (search.value) params.search = search.value
    if (areaFilter.value) params.area_name = areaFilter.value
    if (provinceFilter.value) params.province_name = provinceFilter.value
    if (categoryFilter.value) params.category_id = categoryFilter.value
    const res = await getNationalBooks(params)
    if (res.success) { list.value = res.data || []; total.value = res.pagination?.total || 0 }
  } catch (e) { console.error(e) }
}

async function loadOptions() {
  try {
    const [catRes, areaRes, provRes] = await Promise.allSettled([
      getCategories(), getAreas(), getProvinces()
    ])
    if (catRes.value?.success) categories.value = catRes.value.data || []
    if (areaRes.value?.data?.success) areas.value = areaRes.value.data.data || []
    if (provRes.value?.data?.success) provinces.value = provRes.value.data.data || []
  } catch (e) { console.error(e) }
}

function resetFilters() {
  search.value = ''; areaFilter.value = ''; provinceFilter.value = ''; categoryFilter.value = ''
  loadData(1)
}

async function openDetail(book) {
  detail.value = book
  distribList.value = []
  showDetail.value = true
  // Try to fetch distribution data from the book detail API
  try {
    const res = await api.get(`/v2/national/books/${book.isbn}/stores`, { timeout: 5000 }).catch(() => null)
    if (res?.data?.success) { distribList.value = res.data.data || []; return }
  } catch(e) {}
  // Fallback: try the books API directly
  try {
    const res = await api.get(`/books/${book.isbn}`, { timeout: 5000 })
    if (res.data?.success) {
      const b = res.data.data
      if (b && b.store_id) {
        distribList.value = [{ store_name: '默认门店', area_name: '-', province_name: '-', stock: b.current_stock || 0 }]
      }
    }
  } catch(e) {}
}

onMounted(() => { loadOptions(); loadData(1) })
</script>
