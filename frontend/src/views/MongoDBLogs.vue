<template>
  <div>
    <div class="page-header">
      <h2>审计日志</h2>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <span class="badge" :class="dbStatus.mysql?.connected ? 'badge-success' : 'badge-error'">
          <i class="fas fa-database"></i>
          MySQL {{ dbStatus.mysql?.connected ? '已连接' : '未连接' }}
        </span>
        <span class="badge" :class="dbStatus.mongodb?.connected ? 'badge-success' : 'badge-error'">
          <i class="fas fa-leaf"></i>
          MongoDB {{ dbStatus.mongodb?.connected ? '已连接' : '未连接' }}
        </span>
        <span class="badge" :class="dbStatus.redis?.connected ? 'badge-success' : 'badge-error'">
          <i class="fas fa-bolt"></i>
          Redis {{ dbStatus.redis?.connected ? '已连接' : '未连接' }}
        </span>
      </div>
    </div>

    <!-- 数据库概览卡片 -->
    <div class="stats-row" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-bottom:16px">
      <div style="background:#fff;padding:14px 18px;border-radius:8px;box-shadow:0 1px 3px rgba(0,0,0,0.06)">
        <div style="font-size:12px;color:#999;margin-bottom:4px"><i class="fas fa-database"></i> MySQL</div>
        <div style="font-size:20px;font-weight:700;color:#1677ff">{{ dbStatus.mysql?.books ?? '-' }} <span style="font-size:12px;font-weight:400;color:#999">本图书</span></div>
        <div style="font-size:13px;color:#666;margin-top:2px">{{ dbStatus.mysql?.audit_logs ?? '-' }} 条审计日志</div>
      </div>
      <div style="background:#fff;padding:14px 18px;border-radius:8px;box-shadow:0 1px 3px rgba(0,0,0,0.06)">
        <div style="font-size:12px;color:#999;margin-bottom:4px"><i class="fas fa-leaf"></i> MongoDB</div>
        <div style="font-size:20px;font-weight:700;color:#52c41a">{{ dbStatus.mongodb?.collections ?? '-' }} <span style="font-size:12px;font-weight:400;color:#999">个集合</span></div>
        <div style="font-size:13px;color:#666;margin-top:2px">{{ dbStatus.mongodb?.total_documents?.toLocaleString() ?? '-' }} 条文档</div>
      </div>
      <div style="background:#fff;padding:14px 18px;border-radius:8px;box-shadow:0 1px 3px rgba(0,0,0,0.06)">
        <div style="font-size:12px;color:#999;margin-bottom:4px"><i class="fas fa-bolt"></i> Redis</div>
        <div style="font-size:20px;font-weight:700;color:#fa8c16">{{ dbStatus.redis?.keys ?? '-' }} <span style="font-size:12px;font-weight:400;color:#999">个键</span></div>
        <div style="font-size:13px;color:#666;margin-top:2px">{{ dbStatus.redis?.used_memory_mb ?? '-' }} MB</div>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <div class="search-input-group">
        <input v-model="filterUser" placeholder="按用户筛选" @keyup.enter="loadLogs(1)">
        <button @click="loadLogs(1)"><i class="fas fa-search"></i></button>
      </div>
      <select v-model="filterSource" @change="loadLogs(1)">
        <option value="">全部数据源</option>
        <option value="MySQL">MySQL</option>
        <option value="MongoDB">MongoDB</option>
      </select>
      <select v-model="filterLevel" @change="loadLogs(1)">
        <option value="">全部级别</option>
        <option value="info">信息</option>
        <option value="warning">警告</option>
        <option value="error">错误</option>
      </select>
    </div>

    <!-- 审计日志表格 -->
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th style="width:70px">数据源</th>
            <th style="width:160px">时间</th>
            <th>用户</th>
            <th>模块</th>
            <th>操作</th>
            <th>详情</th>
            <th style="width:70px">状态</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="log in filteredLogs" :key="log.id">
            <td><span class="badge" :class="log.source === 'MongoDB' ? 'badge-success' : 'badge-info'">{{ log.source }}</span></td>
            <td style="font-size:12px;color:#666">{{ formatTime(log.timestamp) }}</td>
            <td><strong>{{ log.user }}</strong></td>
            <td><span class="badge badge-default">{{ log.module || '-' }}</span></td>
            <td><span class="badge" :class="getActionBadge(log.action)">{{ log.action || '-' }}</span></td>
            <td style="max-width:250px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" :title="log.details">
              {{ log.details || '-' }}
            </td>
            <td><span class="badge" :class="log.success ? 'badge-success' : 'badge-error'">{{ log.success ? '成功' : '失败' }}</span></td>
          </tr>
          <tr v-if="filteredLogs.length === 0">
            <td colspan="7" class="empty-state"><i class="fas fa-clipboard-list"></i><p>暂无审计日志</p></td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="pagination" v-if="total > 0">
      <button :disabled="page <= 1" @click="loadLogs(page - 1)"><i class="fas fa-chevron-left"></i></button>
      <span class="page-info">第 {{ page }} / {{ totalPages }} 页 (共 {{ total }} 条)</span>
      <button :disabled="page >= totalPages" @click="loadLogs(page + 1)"><i class="fas fa-chevron-right"></i></button>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../api'

const logs = ref([])
const dbStatus = ref({ mysql: {}, mongodb: {}, redis: {} })
const filterUser = ref('')
const filterSource = ref('')
const filterLevel = ref('')
const page = ref(1)
const total = ref(0)
const perPage = ref(20)
const totalPages = computed(() => Math.ceil(total.value / perPage.value) || 1)

const filteredLogs = computed(() => {
  let items = logs.value
  if (filterSource.value) items = items.filter(l => l.source === filterSource.value)
  if (filterLevel.value) items = items.filter(l => l.level === filterLevel.value)
  if (filterUser.value) items = items.filter(l => (l.user || '').toLowerCase().includes(filterUser.value.toLowerCase()))
  return items
})

function formatTime(ts) {
  if (!ts) return '-'
  return new Date(ts).toLocaleString('zh-CN')
}
function getActionBadge(action) {
  const map = { create: 'badge-success', update: 'badge-warning', delete: 'badge-error', search: 'badge-info', login: 'badge-default', export: 'badge-info' }
  return map[action] || 'badge-default'
}

async function loadLogs(p) {
  page.value = p
  try {
    const res = await api.get('/system/audit/all', { params: { page: p, per_page: perPage.value } })
    if (res.success) {
      logs.value = res.data || []
      total.value = res.pagination?.total || 0
    }
  } catch (e) { console.error(e) }
}

async function loadDbStatus() {
  try {
    const res = await api.get('/system/databases')
    if (res.success) dbStatus.value = res.data
  } catch (e) { console.error(e) }
}

onMounted(() => { loadDbStatus(); loadLogs(1) })
</script>