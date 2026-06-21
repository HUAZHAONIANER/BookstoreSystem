<template>
  <div class="app-container">
    <aside class="sidebar">
      <div class="sidebar-header">
        <i class="fas fa-book-open"></i>
        <h2>书籍管理系统</h2>
      </div>
      <nav class="sidebar-nav">
        <ul>
          <li v-for="item in navItems" :key="item.path"
              class="nav-item"
              :class="{ active: $route.path === item.path }"
              @click="navigate(item.path)">
            <i :class="item.icon"></i>
            <span>{{ item.label }}</span>
          </li>
        </ul>
      </nav>
      <div class="sidebar-footer">
        <div class="user-info">
          <i class="fas fa-user-circle"></i>
          <span>{{ authStore.username }}</span>
        </div>
        <button class="btn-logout" @click="handleLogout" title="退出登录">
          <i class="fas fa-sign-out-alt"></i>
        </button>
      </div>
    </aside>
    <main class="main-content">
      <header class="top-header">
        <div class="header-left">
          <h1>{{ $route.meta.title || '页面' }}</h1>
        </div>
        <div class="header-right">
          <span class="text-muted" style="font-size:13px">{{ authStore.role === 'admin' ? '管理员' : authStore.role === 'manager' ? '经理' : '收银员' }}</span>
        </div>
      </header>
      <div class="content-area">
        <router-view />
      </div>
    </main>
  </div>
</template>
<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const navItems = [
  { path: '/dashboard', icon: 'fas fa-chart-pie', label: '全国数据概览' },
  { path: '/books', icon: 'fas fa-book', label: '图书管理' },
  { path: '/inventory', icon: 'fas fa-warehouse', label: '库存管理' },
  { path: '/purchases', icon: 'fas fa-shopping-cart', label: '进货管理' },
  { path: '/sales', icon: 'fas fa-cash-register', label: '销售管理' },
  { path: '/suppliers', icon: 'fas fa-truck', label: '供应商管理' },
  { path: '/reports', icon: 'fas fa-chart-line', label: '统计报表' },
  { path: '/regions', icon: 'fas fa-map-marked-alt', label: '区域管理' },
  { path: '/national-books', icon: 'fas fa-globe', label: '全国图书资源库' },
  { path: '/batch-import', icon: 'fas fa-upload', label: '批量导入' },
  { path: '/mongo-logs', icon: 'fas fa-database', label: '审计日志' },
  { path: '/system-settings', icon: 'fas fa-cog', label: '系统设置' }
]

function navigate(path) {
  router.push(path)
}

function handleLogout() {
  authStore.logout()
  router.push('/login')
}
</script>