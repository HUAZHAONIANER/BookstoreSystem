<template>
  <div>
    <div class="page-header"><h2>区域管理</h2></div>
    <div class="tabs">
      <div v-for="t in tabs" :key="t.key" :class="['tab-item', { active: activeTab === t.key }]" @click="activeTab = t.key">{{ t.label }}</div>
    </div>
    <div v-if="activeTab === 'regions'" class="table-container">
      <table class="data-table">
        <thead><tr><th>ID</th><th>区域名称</th><th>区域编码</th><th>区域等级</th><th>描述</th></tr></thead>
        <tbody>
          <tr v-for="r in regions" :key="r.region_id">
            <td>{{ r.region_id }}</td><td>{{ r.region_name }}</td><td>{{ r.region_code }}</td>
            <td><span class="badge badge-info">{{ levelLabel(r.region_level) }}</span></td><td>{{ r.description || '-' }}</td>
          </tr>
          <tr v-if="regions.length === 0"><td colspan="5" class="empty-state"><i class="fas fa-map-marked-alt"></i><p>暂无数据</p></td></tr>
        </tbody>
      </table>
    </div>
    <div v-if="activeTab === 'stores'" class="table-container">
      <table class="data-table">
        <thead><tr><th>ID</th><th>门店名称</th><th>门店编码</th><th>所属区域</th><th>地址</th><th>状态</th></tr></thead>
        <tbody>
          <tr v-for="s in stores" :key="s.store_id">
            <td>{{ s.store_id }}</td><td>{{ s.store_name }}</td><td>{{ s.store_code || '-' }}</td>
            <td>{{ s.region_name || '-' }}</td><td>{{ s.address || '-' }}</td>
            <td><span :class="s.status === 'active' ? 'badge badge-success' : 'badge badge-error'">{{ s.status === 'active' ? '营业中' : '停业' }}</span></td>
          </tr>
          <tr v-if="stores.length === 0"><td colspan="6" class="empty-state"><i class="fas fa-store"></i><p>暂无数据</p></td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
<script setup>
import { ref, onMounted, watch } from 'vue'
import api from '../api'

const activeTab = ref('regions')
const regions = ref([])
const stores = ref([])

const tabs = [{ key: 'regions', label: '区域列表' }, { key: 'stores', label: '门店列表' }]

function levelLabel(l) {
  const map = { area: '大区', province: '省/直辖市', city: '市/地区', district: '区/县' }
  return map[l] || l || '-'
}

async function loadRegions() {
  try { const res = await api.get('/regions'); if (res.success) regions.value = res.data || [] } catch (e) { console.error(e) }
}
async function loadStores() {
  try { const res = await api.get('/stores'); if (res.success) stores.value = res.data || [] } catch (e) { console.error(e) }
}

watch(activeTab, t => { if (t === 'regions') loadRegions(); else loadStores() })
onMounted(() => loadRegions())
</script>
