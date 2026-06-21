<template>
  <div>
    <div class="page-header"><h2>系统设置</h2></div>
    <div class="tabs">
      <div v-for="t in tabs" :key="t.key" :class="['tab-item', { active: activeTab === t.key }]" @click="activeTab = t.key">{{ t.label }}</div>
    </div>
    <div v-if="activeTab === 'categories'" class="table-container">
      <div style="padding:16px">
        <button class="btn btn-sm btn-primary" @click="showCatForm = true; catForm={name:'',parent_id:''}"><i class="fas fa-plus"></i> 新增分类</button>
      </div>
      <table class="data-table">
        <thead><tr><th>ID</th><th>分类名称</th><th>父分类</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="c in categories" :key="c.category_id || c.id">
            <td>{{ c.category_id || c.id }}</td><td>{{ c.category_name || c.name }}</td>
            <td>{{ c.parent_name || c.parent_id || '-' }}</td>
            <td><button class="btn btn-sm btn-danger" @click="handleDelCat(c)"><i class="fas fa-trash"></i></button></td>
          </tr>
          <tr v-if="categories.length === 0"><td colspan="4" class="empty-state"><i class="fas fa-tags"></i><p>暂无分类</p></td></tr>
        </tbody>
      </table>
      <div v-if="showCatForm" class="modal-overlay" @click.self="showCatForm = false">
        <div class="modal-content" style="width:400px">
          <div class="modal-header"><h3>新增分类</h3><button class="close-btn" @click="showCatForm = false">&times;</button></div>
          <div class="modal-body">
            <div class="form-group"><label>分类名称</label><input v-model="catForm.name"></div>
            <div class="form-group"><label>父分类ID (可选)</label><input v-model="catForm.parent_id" type="number"></div>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" @click="showCatForm = false">取消</button>
            <button class="btn btn-primary" @click="handleAddCat">确定</button>
          </div>
        </div>
      </div>
    </div>
    <div v-if="activeTab === 'publishers'" class="table-container">
      <div style="padding:16px">
        <button class="btn btn-sm btn-primary" @click="showPubForm = true; pubForm={name:''}"><i class="fas fa-plus"></i> 新增出版社</button>
      </div>
      <table class="data-table">
        <thead><tr><th>ID</th><th>出版社名称</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="p in publishers" :key="p.publisher_id || p.id">
            <td>{{ p.publisher_id || p.id }}</td><td>{{ p.publisher_name || p.name }}</td>
            <td><button class="btn btn-sm btn-danger" @click="handleDelPub(p)"><i class="fas fa-trash"></i></button></td>
          </tr>
          <tr v-if="publishers.length === 0"><td colspan="3" class="empty-state"><i class="fas fa-print"></i><p>暂无出版社</p></td></tr>
        </tbody>
      </table>
      <div v-if="showPubForm" class="modal-overlay" @click.self="showPubForm = false">
        <div class="modal-content" style="width:400px">
          <div class="modal-header"><h3>新增出版社</h3><button class="close-btn" @click="showPubForm = false">&times;</button></div>
          <div class="modal-body">
            <div class="form-group"><label>出版社名称</label><input v-model="pubForm.name"></div>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" @click="showPubForm = false">取消</button>
            <button class="btn btn-primary" @click="handleAddPub">确定</button>
          </div>
        </div>
      </div>
    </div>
    <div v-if="activeTab === 'users'" class="report-section">
      <h3 style="margin-bottom:12px;font-size:15px">用户管理</h3>
      <table class="data-table">
        <thead><tr><th>用户名</th><th>角色</th><th>区域等级</th></tr></thead>
        <tbody>
          <tr><td>admin</td><td><span class="badge badge-info">管理员</span></td><td>superadmin</td></tr>
          <tr><td>manager</td><td><span class="badge badge-success">经理</span></td><td>store_manager</td></tr>
          <tr><td>cashier</td><td><span class="badge badge-warning">收银员</span></td><td>cashier</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
<script setup>
import { ref, onMounted, watch } from 'vue'
import { getCategories } from '../api'

const activeTab = ref('categories')
const tabs = [{ key: 'categories', label: '分类管理' }, { key: 'publishers', label: '出版社管理' }, { key: 'users', label: '用户管理' }]

const categories = ref([])
const publishers = ref([])
const showCatForm = ref(false)
const catForm = ref({ name: '', parent_id: '' })
const showPubForm = ref(false)
const pubForm = ref({ name: '' })

async function loadCats() {
  try { const res = await getCategories(); if (res.success) categories.value = res.data || [] } catch (e) { console.error(e) }
}
async function loadPubs() {
  try { const { default: api } = await import('../api'); const res = await api.get('/publishers'); if (res.success) publishers.value = res.data || [] } catch (e) { console.error(e) }
}

async function handleAddCat() {
  if (!catForm.value.name) { alert('请输入分类名称'); return }
  try { const { default: api } = await import('../api'); await api.post('/categories', { category_name: catForm.value.name, parent_id: catForm.value.parent_id || undefined }); showCatForm.value = false; await loadCats() }
  catch (e) { alert(e?.message || '添加失败') }
}
async function handleDelCat(c) {
  if (!confirm('确定删除此分类？')) return
  try { const { default: api } = await import('../api'); await api.delete(`/categories/${c.category_id || c.id}`); await loadCats() }
  catch (e) { alert(e?.message || '删除失败') }
}
async function handleAddPub() {
  if (!pubForm.value.name) { alert('请输入出版社名称'); return }
  try { const { default: api } = await import('../api'); await api.post('/publishers', { publisher_name: pubForm.value.name }); showPubForm.value = false; await loadPubs() }
  catch (e) { alert(e?.message || '添加失败') }
}
async function handleDelPub(p) {
  if (!confirm('确定删除此出版社？')) return
  try { const { default: api } = await import('../api'); await api.delete(`/publishers/${p.publisher_id || p.id}`); await loadPubs() }
  catch (e) { alert(e?.message || '删除失败') }
}

watch(activeTab, t => { if (t === 'categories') loadCats(); else if (t === 'publishers') loadPubs() })
onMounted(() => loadCats())
</script>
