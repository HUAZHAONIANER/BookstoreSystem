<template>
  <div>
    <div class="page-header">
      <h2>销售管理</h2>
      <button class="btn btn-primary" @click="openAdd"><i class="fas fa-plus"></i> 新增销售</button>
    </div>
    <div class="filter-bar">
      <input v-model="startDate" type="date">
      <input v-model="endDate" type="date">
      <button class="btn btn-sm btn-secondary" @click="loadData(1)"><i class="fas fa-search"></i> 查询</button>
    </div>
    <div class="table-container">
      <table class="data-table">
        <thead><tr><th>订单号</th><th>会员</th><th>总金额</th><th>支付方式</th><th>状态</th><th>销售日期</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="s in list" :key="s.sales_id">
            <td>{{ s.sales_id }}</td><td>{{ s.member_name || '散客' }}</td>
            <td>{{ formatMoney(s.final_amount) }}</td>
            <td>{{ paymentLabel(s.payment_method) }}</td>
            <td><span :class="statusBadge(s.status)">{{ s.status === 'completed' ? '已完成' : s.status }}</span></td>
            <td>{{ s.sale_date?.slice(0,10) }}</td>
            <td class="actions"><button class="btn btn-sm btn-secondary" @click="openDetail(s)"><i class="fas fa-eye"></i></button></td>
          </tr>
          <tr v-if="list.length === 0"><td colspan="7" class="empty-state"><i class="fas fa-cash-register"></i><p>暂无数据</p></td></tr>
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
        <div class="modal-header"><h3>{{ isDetail ? '销售详情' : '新增销售' }}</h3><button class="close-btn" @click="showModal = false">&times;</button></div>
        <div class="modal-body">
          <div v-if="isDetail">
            <div class="form-row">
              <div class="form-group"><label>销售单号</label><input :value="detail.sales_id" readonly></div>
              <div class="form-group"><label>会员</label><input :value="detail.member_name || '散客'" readonly></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label>总金额</label><input :value="formatMoney(detail.final_amount)" readonly></div>
              <div class="form-group"><label>支付方式</label><input :value="paymentLabel(detail.payment_method)" readonly></div>
            </div>
            <table class="detail-table">
              <thead><tr><th>ISBN</th><th>书名</th><th>数量</th><th>单价</th><th>小计</th></tr></thead>
              <tbody>
                <tr v-for="item in detail.items || []" :key="item.isbn || item.book_isbn">
                  <td>{{ item.isbn || item.book_isbn }}</td><td>{{ item.book_name }}</td><td>{{ item.quantity }}</td><td>{{ formatMoney(item.unit_price) }}</td><td>{{ formatMoney(item.subtotal) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else>
            <div class="form-row">
              <div class="form-group"><label>会员 (可选)</label>
                <select v-model="form.member_id"><option value="">散客</option><option v-for="m in members" :key="m.member_id" :value="m.member_id">{{ m.member_name }}</option></select>
              </div>
              <div class="form-group"><label>支付方式</label>
                <select v-model="form.payment_method"><option value="cash">现金</option><option value="wechat">微信</option><option value="alipay">支付宝</option><option value="card">银行卡</option></select>
              </div>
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
                <tr v-if="!form.items.length"><td colspan="5" class="empty-state" style="padding:20px"><p>请添加销售项</p></td></tr>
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
import { getSales, createSale, getSale, getMembers } from '../api'

const list = ref([])
const members = ref([])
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
const form = ref({ member_id: '', payment_method: 'cash', items: [] })
const newItem = ref({ isbn: '', quantity: 1, unit_price: 0 })

function formatMoney(v) { if (!v && v !== 0) return '-'; return '¥' + Number(v).toFixed(2) }
function statusBadge(s) { return s === 'completed' ? 'badge badge-success' : s === 'cancelled' ? 'badge badge-error' : 'badge badge-default' }
function paymentLabel(v) { return { cash: '现金', wechat: '微信', alipay: '支付宝', card: '银行卡' }[v] || v }
function getDate(d) { const x = new Date(); x.setDate(x.getDate() + d); return x.toISOString().slice(0,10) }

async function loadData(p) {
  page.value = p
  try {
    const res = await getSales({ page: p, per_page: perPage.value, start_date: startDate.value, end_date: endDate.value })
    if (res.success) { list.value = res.data || []; total.value = res.pagination?.total || 0 }
  } catch (e) { console.error(e) }
}

async function loadMembers() {
  try { const res = await getMembers(); if (res.success) members.value = res.data || [] } catch (e) { console.error(e) }
}

function openAdd() {
  isDetail.value = false; form.value = { member_id: '', payment_method: 'cash', items: [] }; newItem.value = { isbn: '', quantity: 1, unit_price: 0 }; showModal.value = true
}

async function openDetail(s) {
  isDetail.value = true
  try { const res = await getSale(s.sales_id); if (res.success) detail.value = res.data || s } catch (e) { detail.value = s; detail.value.items = [] }
  showModal.value = true
}

function addItem() { if (!newItem.value.isbn || !newItem.value.quantity) { alert('请输入ISBN和数量'); return }; form.value.items.push({ ...newItem.value }); newItem.value = { isbn: '', quantity: 1, unit_price: 0 } }

async function handleSave() {
  if (!form.value.items.length) { alert('请至少添加一个销售项'); return }
  submitting.value = true
  try { await createSale(form.value); showModal.value = false; await loadData(1) }
  catch (e) { alert(e?.message || '提交失败') }
  finally { submitting.value = false }
}

onMounted(() => { loadMembers(); loadData(1) })
</script>
