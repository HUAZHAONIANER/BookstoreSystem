<template>
  <div>
    <div class="page-header">
      <h2>供应商管理</h2>
      <button class="btn btn-primary" @click="openAdd"><i class="fas fa-plus"></i> 新增供应商</button>
    </div>
    <div class="table-container">
      <table class="data-table">
        <thead><tr><th>ID</th><th>供应商名称</th><th>联系人</th><th>联系电话</th><th>结算周期</th><th>状态</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="s in list" :key="s.supplier_id">
            <td>{{ s.supplier_id }}</td><td><strong>{{ s.supplier_name }}</strong></td>
            <td>{{ s.contact_person || '-' }}</td><td>{{ s.contact_phone || '-' }}</td>
            <td>{{ s.settlement_cycle ?? '-' }}</td>
            <td><span :class="s.status === 'active' ? 'badge badge-success' : 'badge badge-error'">{{ s.status === 'active' ? '启用' : '停用' }}</span></td>
            <td class="actions">
              <button class="btn btn-sm btn-secondary" @click="openEdit(s)"><i class="fas fa-edit"></i></button>
              <button class="btn btn-sm btn-danger" @click="handleDelete(s)"><i class="fas fa-trash"></i></button>
            </td>
          </tr>
          <tr v-if="list.length === 0"><td colspan="7" class="empty-state"><i class="fas fa-truck"></i><p>暂无数据</p></td></tr>
        </tbody>
      </table>
    </div>

    <div v-if="showModal" class="modal-overlay" @click.self="showModal = false">
      <div class="modal-content" style="width:480px">
        <div class="modal-header"><h3>{{ isEdit ? '编辑供应商' : '新增供应商' }}</h3><button class="close-btn" @click="showModal = false">&times;</button></div>
        <div class="modal-body">
          <div class="form-row">
            <div class="form-group full"><label>*供应商名称</label><input v-model="form.supplier_name" required></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label>联系人</label><input v-model="form.contact_person"></div>
            <div class="form-group"><label>联系电话</label><input v-model="form.contact_phone"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label>地址</label><input v-model="form.address"></div>
            <div class="form-group"><label>结算周期(天)</label><input v-model.number="form.settlement_cycle" type="number"></div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="showModal = false">取消</button>
          <button class="btn btn-primary" @click="handleSave" :disabled="saving">{{ saving ? '保存中...' : '确定' }}</button>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import { getSuppliers, createSupplier, updateSupplier, deleteSupplier } from '../api'

const list = ref([])
const showModal = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const form = ref({ supplier_name: '', contact_person: '', contact_phone: '', address: '', settlement_cycle: '' })

async function loadData() {
  try { const res = await getSuppliers(); if (res.success) list.value = res.data || [] } catch (e) { console.error(e) }
}

function openAdd() { isEdit.value = false; form.value = { supplier_name: '', contact_person: '', contact_phone: '', address: '', settlement_cycle: '' }; showModal.value = true }
function openEdit(s) { isEdit.value = true; form.value = { ...s }; showModal.value = true }

async function handleSave() {
  if (!form.value.supplier_name) { alert('请输入供应商名称'); return }
  saving.value = true
  try {
    if (isEdit.value) { await updateSupplier(form.value.supplier_id, form.value) } else { await createSupplier(form.value) }
    showModal.value = false; await loadData()
  } catch (e) { alert(e?.message || '操作失败') }
  finally { saving.value = false }
}

async function handleDelete(s) {
  if (!confirm(`确定删除供应商 ${s.supplier_name} 吗？`)) return
  try { await deleteSupplier(s.supplier_id); await loadData() }
  catch (e) { alert(e?.message || '删除失败') }
}

onMounted(() => loadData())
</script>
