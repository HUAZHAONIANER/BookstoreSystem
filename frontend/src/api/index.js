import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' }
})

api.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = token
  }
  return config
})

api.interceptors.response.use(
  res => res.data,
  err => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('username')
      window.location.hash = '#/login'
    }
    return Promise.reject(err.response?.data || err)
  }
)

export function login(username, password) { return api.post('/login', { username, password }) }
export function getBooks(params) { return api.get('/books', { params }) }
export function getBook(isbn) { return api.get(`/books/${isbn}`) }
export function createBook(data) { return api.post('/books', data) }
export function updateBook(isbn, data) { return api.put(`/books/${isbn}`, data) }
export function deleteBook(isbn) { return api.delete(`/books/${isbn}`) }
export function getInventory(params) { return api.get('/inventory', { params }) }
export function adjustInventory(data) { return api.post('/inventory/adjust', data) }
export function getPurchases(params) { return api.get('/purchases', { params }) }
export function createPurchase(data) { return api.post('/purchases', data) }
export function getPurchase(id) { return api.get(`/purchases/${id}`) }
export function getSales(params) { return api.get('/sales', { params }) }
export function createSale(data) { return api.post('/sales', data) }
export function getSale(id) { return api.get(`/sales/${id}`) }
export function getCategories() { return api.get('/categories') }
export function getPublishers() { return api.get('/publishers') }
export function getWarehouses() { return api.get('/warehouses') }
export function getSuppliers(params) { return api.get('/suppliers', { params }) }
export function createSupplier(data) { return api.post('/suppliers', data) }
export function updateSupplier(id, data) { return api.put(`/suppliers/${id}`, data) }
export function deleteSupplier(id) { return api.delete(`/suppliers/${id}`) }
export function getMembers(params) { return api.get('/members', { params }) }
export function createMember(data) { return api.post('/members', data) }
export function updateMember(id, data) { return api.put(`/members/${id}`, data) }
export function deleteMember(id) { return api.delete(`/members/${id}`) }
export function getStatsSales(params) { return api.get('/statistics/sales', { params }) }
export function getStatsInventory() { return api.get('/statistics/inventory') }
export function getStatsPurchases(params) { return api.get('/statistics/purchases', { params }) }
export function getStatsMembers(params) { return api.get('/statistics/members', { params }) }

// === 全国图书大数据 V2 API ===
export function getNationalDashboard() { return api.get('/v2/statistics/national/dashboard') }
export function getNationalBookStats(dim) { return api.get('/v2/statistics/national/books', { params: { dim: dim || "area" } }) }
export function getNationalSales() { return api.get('/v2/statistics/national/sales') }
export function getNationalInventory() { return api.get('/v2/statistics/national/inventory') }
export function getNationalBooks(params) { return api.get('/v2/national/books', { params }) }
export function getAreas() { return api.get('/v2/regions/areas') }
export function getProvinces() { return api.get('/v2/regions/provinces') }
export function getCities() { return api.get('/v2/regions/cities') }
export function getStoresV2() { return api.get('/v2/stores') }

export default api

// === MongoDB NoSQL API ===
export function getAuditLogs(params) { return api.get('/mongo/audit-logs', { params }) }
export function getAuditStats() { return api.get('/mongo/audit-logs/stats') }
export function createAuditLog(data) { return api.post('/mongo/audit-logs', data) }
export function getBookMeta(isbn) { return api.get('/mongo/book-meta/' + isbn) }
export function updateBookMeta(isbn, data) { return api.put('/mongo/book-meta/' + isbn, data) }
export function addBookReview(isbn, data) { return api.post('/mongo/book-meta/' + isbn + '/review', data) }
export function addBookEdition(isbn, data) { return api.post('/mongo/book-meta/' + isbn + '/edition', data) }
export function getUserActivity(params) { return api.get('/mongo/user-activity', { params }) }
export function trackActivity(data) { return api.post('/mongo/user-activity', data) }