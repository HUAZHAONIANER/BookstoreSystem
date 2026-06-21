<template>
  <div>
    <div class="page-header"><h2>批量导入</h2></div>
    <div class="report-section">
      <h3 style="margin-bottom:12px;font-size:15px">上传 CSV 文件</h3>
      <div class="upload-zone" @click="triggerUpload">
        <i class="fas fa-cloud-upload-alt"></i>
        <p v-if="!selectedFile">点击选择 CSV 文件</p>
        <p v-else><strong>{{ selectedFile.name }}</strong> ({{ (selectedFile.size / 1024).toFixed(1) }} KB)</p>
      </div>
      <input ref="fileInput" type="file" accept=".csv" style="display:none" @change="onFileChange">
      <div v-if="result" :class="['alert', result.success ? 'alert-success' : 'alert-error']">
        <p>{{ result.message }}</p>
        <p v-if="result.data">成功: {{ result.data.success_count }}, 失败: {{ result.data.fail_count }}</p>
      </div>
      <div style="display:flex;gap:8px;margin-top:12px">
        <button class="btn btn-primary" :disabled="!selectedFile || uploading" @click="handleUpload">
          <i class="fas fa-upload"></i> {{ uploading ? '上传中...' : '开始导入' }}
        </button>
        <button class="btn btn-secondary" @click="downloadTemplate"><i class="fas fa-download"></i> 下载模板</button>
      </div>
    </div>
    <div class="report-section">
      <h3 style="margin-bottom:8px;font-size:15px">导入说明</h3>
      <ul style="padding-left:20px;color:#666;font-size:13px;line-height:1.8">
        <li>CSV 文件需包含：isbn, book_name, author, publisher_name, category_name, price, current_stock</li>
        <li>文件编码必须为 UTF-8</li>
        <li>第一行为列标题</li>
      </ul>
    </div>
  </div>
</template>
<script setup>
import { ref } from 'vue'
import api from '../api'

const fileInput = ref(null)
const selectedFile = ref(null)
const uploading = ref(false)
const result = ref(null)

function triggerUpload() { fileInput.value?.click() }
function onFileChange(e) { selectedFile.value = e.target.files[0] || null; result.value = null }

async function handleUpload() {
  if (!selectedFile.value) return
  uploading.value = true; result.value = null
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    const res = await api.post('/batch/import', formData, { headers: { 'Content-Type': 'multipart/form-data' }, timeout: 60000 })
    result.value = res.data || res
  } catch (e) { result.value = { success: false, message: e?.message || '导入失败' } }
  finally { uploading.value = false }
}

function downloadTemplate() {
  const csv = 'isbn,book_name,author,publisher_name,category_name,price,current_stock\n9787111111111,示例图书,作者名,出版社名称,分类名称,39.00,10\n'
  const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a'); a.href = url; a.download = '导入模板.csv'; a.click()
  URL.revokeObjectURL(url)
}
</script>
