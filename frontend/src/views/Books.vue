<template>
  <div>
    <div class="page-header">
      <h2>图书管理</h2>
      <button class="btn btn-primary" @click="openAdd"><i class="fas fa-plus"></i> 新增图书</button>
    </div>
    <div class="filter-bar">
      <div class="search-input-group">
        <input v-model="search" placeholder="搜索书名/作者/ISBN" @keyup.enter="loadBooks(1)">
        <button @click="loadBooks(1)"><i class="fas fa-search"></i></button>
      </div>
      <select v-model="categoryFilter" @change="loadBooks(1)">
        <option value="">全部分类</option>
        <option v-for="c in categories" :key="c.category_id" :value="c.category_id">{{ c.category_name }}</option>
      </select>
      <select v-model="publisherFilter" @change="loadBooks(1)">
        <option value="">全部出版社</option>
        <option v-for="p in publishers" :key="p.publisher_id" :value="p.publisher_id">{{ p.publisher_name }}</option>
      </select>
    </div>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr><th>ISBN</th><th>书名</th><th>作者</th><th>出版社</th><th>分类</th><th>定价</th><th>库存</th><th>操作</th></tr>
        </thead>
        <tbody>
          <tr v-for="b in books" :key="b.isbn">
            <td>{{ b.isbn }}</td>
            <td><strong>{{ b.book_name }}</strong></td>
            <td>{{ b.author }}</td>
            <td>{{ b.publisher_name }}</td>
            <td>{{ b.category_name }}</td>
            <td>{{ formatMoney(b.price) }}</td>
            <td><span :class="getStockBadge(b.current_stock)">{{ b.current_stock ?? '-' }}</span></td>
            <td class="actions">
              <button class="btn btn-sm btn-secondary" @click="openEdit(b)"><i class="fas fa-edit"></i></button>
              <button class="btn btn-sm btn-danger" @click="handleDelete(b)"><i class="fas fa-trash"></i></button>
            </td>
          </tr>
          <tr v-if="books.length === 0"><td colspan="8" class="empty-state"><i class="fas fa-book"></i><p>暂无数据</p></td></tr>
        </tbody>
      </table>
    </div>
    <div class="pagination">
      <button :disabled="page <= 1" @click="loadBooks(page - 1)"><i class="fas fa-chevron-left"></i></button>
      <span class="page-info">第 {{ page }} / {{ totalPages }} 页 (共 {{ total }} 条)</span>
      <button :disabled="page >= totalPages" @click="loadBooks(page + 1)"><i class="fas fa-chevron-right"></i></button>
    </div>

    <div v-if="showModal" class="modal-overlay" @click.self="showModal = false">
      <div class="modal-content">
        <div class="modal-header"><h3>{{ isEdit ? '编辑图书' : '新增图书' }}</h3><button class="close-btn" @click="showModal = false">&times;</button></div>
        <div class="modal-body">
          <div v-if="formError" class="alert alert-error">{{ formError }}</div>
          <div class="form-row">
            <div class="form-group"><label>ISBN</label><input v-model="form.isbn" :readonly="isEdit" required></div>
            <div class="form-group"><label>书名</label><input v-model="form.book_name" required></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label>作者</label><input v-model="form.author"></div>
            <div class="form-group"><label>出版社</label><select v-model="form.publisher_id"><option value="">请选择</option><option v-for="p in publishers" :key="p.publisher_id" :value="p.publisher_id">{{ p.publisher_name }}</option></select></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label>分类</label><select v-model="form.category_id"><option value="">请选择</option><option v-for="c in categories" :key="c.category_id" :value="c.category_id">{{ c.category_name }}</option></select></div>
            <div class="form-group"><label>定价</label><input v-model="form.price" type="number" step="0.01"></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label>{{ isEdit ? '库存量' : '新增数量' }}</label><input v-if="isEdit" v-model="form.current_stock" type="number"><input v-else v-model="form.add_quantity" type="number"></div>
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
import { getBooks, createBook, updateBook, deleteBook, getCategories, getPublishers } from '../api'

const books = ref([])
const categories = ref([])
const publishers = ref([])
const search = ref('')
const categoryFilter = ref('')
const publisherFilter = ref('')
const page = ref(1)
const total = ref(0)
const perPage = ref(20)
const totalPages = computed(() => Math.ceil(total.value / perPage.value) || 1)

import { computed } from 'vue'

const showModal = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const formError = ref('')
const form = ref(emptyForm())

function emptyForm() {
  return { isbn: '', book_name: '', author: '', publisher_id: '', category_id: '', price: '', add_quantity: '' }
}

function formatMoney(v) {
  if (!v && v !== 0) return '-'
  return '¥' + Number(v).toFixed(2)
}

function getStockBadge(stock) {
  if (stock === null || stock === undefined) return 'badge badge-default'
  if (stock === 0) return 'badge badge-error'
  if (stock <= 5) return 'badge badge-warning'
  return 'badge badge-success'
}

async function loadBooks(p) {
  page.value = p
  try {
    const res = await getBooks({ page: p, per_page: perPage.value, search: search.value, category_id: categoryFilter.value, publisher_id: publisherFilter.value })
    if (res.success) { books.value = res.data || []; total.value = res.pagination?.total || 0 }
  } catch (e) { console.error(e) }
}

async function loadOptions() {
  try {
    const [catRes, pubRes] = await Promise.all([getCategories(), getPublishers()])
    if (catRes.success) categories.value = catRes.data || []
    if (pubRes.success) publishers.value = pubRes.data || []
  } catch (e) { console.error(e) }
}

function openAdd() {
  isEdit.value = false
  form.value = emptyForm()
  formError.value = ''
  showModal.value = true
}

function openEdit(book) {
  isEdit.value = true
  form.value = { isbn: book.isbn, book_name: book.book_name, author: book.author || '', publisher_id: book.publisher_id || '', category_id: book.category_id || '', price: book.price ?? '', current_stock: book.current_stock ?? '' }
  formError.value = ''
  showModal.value = true
}

async function handleSave() {
  if (!form.value.isbn || !form.value.book_name) { formError.value = 'ISBN 和书名为必填项'; return }
  saving.value = true
  formError.value = ''
  try {
    // 过滤空值，避免后端400错误
    const data = {}
    for (const [k, v] of Object.entries(form.value)) {
      if (v !== '' && v !== null && v !== undefined) data[k] = v
    }
    if (isEdit.value) {
      await updateBook(form.value.isbn, data)
    } else {
      await createBook(data)
    }
    showModal.value = false
    await loadBooks(page.value)
  } catch (e) { formError.value = e?.message || '操作失败' }
  finally { saving.value = false }
}

async function handleDelete(book) {
  if (!confirm(`确定要删除图书《${book.book_name}》吗？`)) return
  try {
    const res = await deleteBook(book.isbn)
    if (res.success) await loadBooks(page.value)
  } catch (e) { alert(e?.message || '删除失败') }
}

onMounted(() => { loadOptions(); loadBooks(1) })
</script>
