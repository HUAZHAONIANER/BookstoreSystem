import { createRouter, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  { path: '/login', name: 'Login', component: () => import('../views/Login.vue') },
  {
    path: '/',
    component: () => import('../components/AppLayout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'Dashboard', component: () => import('../views/Dashboard.vue'), meta: { title: '全国数据概览' } },
      { path: 'books', name: 'Books', component: () => import('../views/Books.vue'), meta: { title: '图书管理' } },
      { path: 'inventory', name: 'Inventory', component: () => import('../views/Inventory.vue'), meta: { title: '库存管理' } },
      { path: 'purchases', name: 'Purchases', component: () => import('../views/Purchases.vue'), meta: { title: '进货管理' } },
      { path: 'sales', name: 'Sales', component: () => import('../views/Sales.vue'), meta: { title: '销售管理' } },
      { path: 'suppliers', name: 'Suppliers', component: () => import('../views/Suppliers.vue'), meta: { title: '供应商管理' } },
      { path: 'reports', name: 'Reports', component: () => import('../views/Reports.vue'), meta: { title: '统计报表' } },
      { path: 'regions', name: 'Regions', component: () => import('../views/Regions.vue'), meta: { title: '区域管理' } },
      { path: 'national-books', name: 'NationalBooks', component: () => import('../views/NationalBooks.vue'), meta: { title: '全国图书资源库' } },
      { path: 'batch-import', name: 'BatchImport', component: () => import('../views/BatchImport.vue'), meta: { title: '批量导入' } },
      { path: 'mongo-logs', name: 'MongoDBLogs', component: () => import('../views/MongoDBLogs.vue'), meta: { title: '审计日志' } },
      { path: 'system-settings', name: 'SystemSettings', component: () => import('../views/SystemSettings.vue'), meta: { title: '系统设置' } }
    ]
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const auth = useAuthStore()
  if (to.name !== 'Login' && !auth.isLoggedIn) {
    next('/login')
  } else if (to.name === 'Login' && auth.isLoggedIn) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router