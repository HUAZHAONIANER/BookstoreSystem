<template>
  <div>
    <div class="page-header">
      <h2>库存管理</h2>
      <button class="btn btn-primary" @click="openAdjust"><i class="fas fa-sliders-h"></i> 库存调整</button>
    </div>
    <div class="filter-bar">
      <div class="search-input-group">
        <input v-model="search" placeholder="搜索书名/ISBN" @keyup.enter="loadData(1)">
        <button @click="loadData(1)"><i class="fas fa-search"></i></button>
      </div>
      <select v-model="warehouseFilter" @change="loadData(1)">
        <option value="">全部仓库</option>
        <option v-for="w in warehouses" :key="w.warehouse_id" :value="w.warehouse_id">{{ w.warehouse_name }}</option>
      </select>
    </div>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr><th>ISBN</th><th>书名</th><th>仓库</th><th>当前库存</th><th>安全库存</th><th>状态</th><th>操作</th></tr>
        </thead>
        <tbody>
          <tr v-for="item in list" :key="item.isbn + (item.warehouse_id || '')">
            <td>{{ item.isbn }}</td>
            <td><strong>{{ item.book_name }}</strong></td>
            <td>{{ item.warehouse_name || '-' }}</td>
            <td>{{ item.current_stock ?? item.quantity ?? '-' }}</td>
            <td>{{ item.safety_stock ?? '-' }}</td>
            <td><span :class="getBadge(item)">{{ getStatus(item) }}</span></td>
            <td class="actions">
              <button class="btn btn-sm btn-secondary" @click="openItemEdit(item)"><i class="fas fa-edit"></i></button>
            </td>
          </tr>
          <tr v-if="list.length === 0"><td colspan="7" class="empty-state"><i class="fas fa-boxes"></i><p>暂无数据</p></td></tr>
        </tbody>
      </table>
    </div>
    <div class="pagination">
      <button :disabled="page <= 1" @click="loadData(page - 1)"><i class="fas fa-chevron-left"></i></button>
      <span class="page-info">第 {{ page }} / {{ totalPages }} 页 (共 {{ total }} 条)</span>
      <button :disabled="page >= totalPages" @click="loadData(page + 1)"><i class="fas fa-chevron-right"></i></button>
    </div>

    <div v-if="showAdjust" class="modal-overlay" @click.self="showAdjust = false">
      <div class="modal-content" style="width:480px">
        <div class="modal-header"><h3>库存调整</h3><button class="close-btn" @click="showAdjust = false">&times;</button></div>
        <div class="modal-body">
          <div class="form-row">
            <div class="form-group full"><label>图书 (ISBN)</label><input v-model="adjustForm.isbn" placeholder="输入ISBN"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label>调整数量</label><input v-model.number="adjustForm.adjustment_quantity" type="number" placeholder="正数入库，负数出库"></div>
            <div class="form-group"><label>调整类型</label><select v-model="adjustForm.adjust_type"><option value="manual">手动调整</option><option value="damage">报损</option><option value="check">盘点</option></select></div>
          </div>
          <div class="form-row">
            <div class="form-group full"><label>备注</label><input v-model="adjustForm.reason" placeholder="调整原因"></div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showAdjust = false">取消</button>
          <button class="btn btn-primary" @click="handleAdjust" :disabled="adjusting">{{ adjusting ? '提交中...' : '确定' }}</button>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import { getInventory, adjustInventory, getWarehouses } from '../api'

const list = ref([])
const warehouses = ref([])
const search = ref('')
const warehouseFilter = ref('')
const page = ref(1)
const total = ref(0)
const perPage = ref(20)
const totalPages = computed(() => Math.ceil(total.value / perPage.value) || 1)

const showAdjust = ref(false)
const adjusting = ref(false)
const adjustForm = ref({ isbn: '', adjustment_quantity: 0, adjust_type: 'manual', reason: '' })

function getBadge(item) {
  const stock = item.current_stock ?? item.quantity ?? 0
  if (stock <= 0) return 'badge badge-error'
  if (stock <= 5) return 'badge badge-warning'
  return 'badge badge-success'
}
function getStatus(item) {
  const stock = item.current_stock ?? item.quantity ?? 0
  if (stock <= 0) return '缺货'
  if (stock <= 5) return '库存不足'
  return '正常'
}

async function loadData(p) {
  page.value = p
  try {
    const res = await getInventory({ page: p, per_page: perPage.value, search: search.value, warehouse_id: warehouseFilter.value || undefined })
    if (res.success) { list.value = res.data || []; total.value = res.pagination?.total || 0 }
  } catch (e) { console.error(e) }
}

async function loadWarehouses() {
  try {
    const res = await getWarehouses()
    if (res.success) warehouses.value = res.data || []
  } catch (e) { console.error(e) }
}

function openAdjust() {
  adjustForm.value = { isbn: '', adjustment_quantity: 0, adjust_type: 'manual', reason: '' }
  showAdjust.value = true
}

function openItemEdit(item) {
  adjustForm.value = { isbn: item.isbn, adjustment_quantity: 0, adjust_type: 'manual', reason: '' }
  showAdjust.value = true
}

async function handleAdjust() {
  if (!adjustForm.value.isbn || !adjustForm.value.adjustment_quantity) { alert('请输入ISBN和调整数量'); return }
  adjusting.value = true
  try {
    await adjustInventory(adjustForm.value)
    showAdjust.value = false
    await loadData(page.value)
  } catch (e) { alert(e?.message || '调整失败') }
  finally { adjusting.value = false }
}

onMounted(() => { loadWarehouses(); loadData(1) })
</script>
