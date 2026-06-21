<template>
  <div>
    <div class="page-header">
      <h2>进货管理</h2>
      <button class="btn btn-primary" @click="openAdd"><i class="fas fa-plus"></i> 新增进货</button>
    </div>
    <div class="filter-bar">
      <input v-model="startDate" type="date">
      <input v-model="endDate" type="date">
      <button class="btn btn-sm btn-secondary" @click="loadData(1)"><i class="fas fa-search"></i> 查询</button>
    </div>

    <div class="table-container">
      <table class="data-table">
        <thead><tr><th>订单号</th><th>供应商</th><th>总金额</th><th>状态</th><th>下单日期</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="p in list" :key="p.purchase_id">
            <td>{{ p.purchase_id }}</td>
            <td>{{ p.supplier_name }}</td>
            <td>{{ formatMoney(p.total_amount) }}</td>
            <td><span :class="statusBadge(p.status)">{{ p.status }}</span></td>
            <td>{{ p.order_date?.slice(0,10) }}</td>
            <td class="actions">
              <button class="btn btn-sm btn-secondary" @click="openDetail(p)"><i class="fas fa-eye"></i></button>
            </td>
          </tr>
          <tr v-if="list.length === 0"><td colspan="6" class="empty-state"><i class="fas fa-shopping-cart"></i><p>暂无数据</p></td></tr>
        </tbody>
      </table>
    </div>
    <div class="pagination">
      <button :disabled="page <= 1" @click="loadData(page - 1)"><i class="fas fa-chevron-left"></i></button>
      <span class="page-info">第 {{ page }} / {{ totalPages }} 页 (共 {{ total }} 条)</span>
      <button :disabled="page >= totalPages" @click="loadData(page + 1)"><i class="fas fa-chevron-right"></i></button>
    </div>

    <div v-if="showModal" class="modal-overlay" @click.self="showModal = false">
      <div class="modal-content" style="width:640px">
        <div class="modal-header"><h3>{{ isDetail ? '进货详情' : '新增进货' }}</h3><button class="close-btn" @click="showModal = false">&times;</button></div>
        <div class="modal-body">
          <div v-if="isDetail">
            <div class="form-row">
              <div class="form-group"><label>订单号</label><input :value="detail.purchase_id" readonly></div>
              <div class="form-group"><label>供应商</label><input :value="detail.supplier_name" readonly></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label>总金额</label><input :value="formatMoney(detail.total_amount)" readonly></div>
              <div class="form-group"><label>状态</label><input :value="detail.status" readonly></div>
            </div>
            <table class="detail-table">
              <thead><tr><th>ISBN</th><th>书名</th><th>数量</th><th>单价</th><th>小计</th></tr></thead>
              <tbody>
                <tr v-for="item in detail.items || []" :key="item.isbn">
                  <td>{{ item.isbn }}</td><td>{{ item.book_name }}</td><td>{{ item.quantity }}</td><td>{{ formatMoney(item.unit_price) }}</td><td>{{ formatMoney(item.subtotal) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else>
            <div class="form-row">
              <div class="form-group"><label>供应商</label><select v-model="form.supplier_id"><option value="">请选择</option><option v-for="s in suppliers" :key="s.supplier_id" :value="s.supplier_id">{{ s.supplier_name }}</option></select></div>
              <div class="form-group"><label>仓库</label><select v-model="form.warehouse_id"><option value="">请选择</option><option v-for="w in warehouses" :key="w.warehouse_id" :value="w.warehouse_id">{{ w.warehouse_name }}</option></select></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label>ISBN</label><input v-model="newItem.isbn" placeholder="输入ISBN"></div>
              <div class="form-group"><label>数量</label><input v-model.number="newItem.quantity" type="number" min="1"></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label>单价</label><input v-model.number="newItem.unit_price" type="number" step="0.01"></div>
              <div class="form-group" style="display:flex;align-items:flex-end">
                <button class="btn btn-sm btn-primary" @click="addItem"><i class="fas fa-plus"></i> 添加</button>
              </div>
            </div>
            <table class="detail-table">
              <thead><tr><th>ISBN</th><th>数量</th><th>单价</th><th>小计</th><th>操作</th></tr></thead>
              <tbody>
                <tr v-for="(item,i) in form.items" :key="i">
                  <td>{{ item.isbn }}</td><td>{{ item.quantity }}</td><td>{{ formatMoney(item.unit_price) }}</td><td>{{ formatMoney(item.quantity * item.unit_price) }}</td>
                  <td><button class="btn btn-sm btn-danger" @click="form.items.splice(i,1)"><i class="fas fa-times"></i></button></td>
                </tr>
                <tr v-if="!form.items.length"><td colspan="5" class="empty-state" style="padding:20px"><p>请添加进货项</p></td></tr>
              </tbody>
            </table>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showModal = false">关闭</button>
          <button v-if="!isDetail" class="btn btn-primary" @click="handleSave" :disabled="submitting">{{ submitting ? '提交中...' : '提交' }}</button>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import { getPurchases, createPurchase, getPurchase, getSuppliers, getWarehouses } from '../api'

const list = ref([])
const suppliers = ref([])
const warehouses = ref([])
const startDate = ref(getDate(-30))
const endDate = ref(getDate(0))
const page = ref(1)
const total = ref(0)
const perPage = ref(20)
const totalPages = computed(() => Math.ceil(total.value / perPage.value) || 1)

const showModal = ref(false)
const isDetail = ref(false)
const detail = ref({ items: [] })
const submitting = ref(false)
const form = ref({ supplier_id: '', warehouse_id: '', items: [] })
const newItem = ref({ isbn: '', quantity: 1, unit_price: 0 })

function formatMoney(v) {
  if (!v && v !== 0) return '-'
  return '¥' + Number(v).toFixed(2)
}
function statusBadge(s) {
  if (s === 'completed') return 'badge badge-success'
  if (s === 'pending') return 'badge badge-warning'
  if (s === 'cancelled') return 'badge badge-error'
  return 'badge badge-default'
}
function getDate(daysAgo) {
  const d = new Date(); d.setDate(d.getDate() + daysAgo); return d.toISOString().slice(0,10)
}

async function loadData(p) {
  page.value = p
  try {
    const res = await getPurchases({ page: p, per_page: perPage.value, start_date: startDate.value, end_date: endDate.value })
    if (res.success) { list.value = res.data || []; total.value = res.pagination?.total || 0 }
  } catch (e) { console.error(e) }
}

async function loadOptions() {
  try {
    const [sRes, wRes] = await Promise.all([getSuppliers(), getWarehouses()])
    if (sRes.success) suppliers.value = sRes.data || []
    if (wRes.success) warehouses.value = wRes.data || []
  } catch (e) { console.error(e) }
}

function openAdd() {
  isDetail.value = false
  form.value = { supplier_id: '', warehouse_id: '', items: [] }
  newItem.value = { isbn: '', quantity: 1, unit_price: 0 }
  showModal.value = true
}

async function openDetail(p) {
  isDetail.value = true
  try {
    const res = await getPurchase(p.purchase_id)
    if (res.success) detail.value = res.data || p
  } catch (e) { detail.value = p; detail.value.items = [] }
  showModal.value = true
}

function addItem() {
  if (!newItem.value.isbn || !newItem.value.quantity) { alert('请输入ISBN和数量'); return }
  form.value.items.push({ ...newItem.value, subtotal: newItem.value.quantity * newItem.value.unit_price })
  newItem.value = { isbn: '', quantity: 1, unit_price: 0 }
}

async function handleSave() {
  if (!form.value.items.length) { alert('请至少添加一个进货项'); return }
  submitting.value = true
  try {
    await createPurchase(form.value)
    showModal.value = false
    await loadData(1)
  } catch (e) { alert(e?.message || '提交失败') }
  finally { submitting.value = false }
}

onMounted(() => { loadOptions(); loadData(1) })
</script>
