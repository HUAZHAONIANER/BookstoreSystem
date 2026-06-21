<template>
  <div class="login-container">
    <div class="login-form">
      <div class="login-header">
        <i class="fas fa-book-open"></i>
        <h1>书籍管理系统</h1>
        <p>专业图书管理解决方案</p>
      </div>
      <div v-if="error" class="alert alert-error">{{ error }}</div>
      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label for="username">用户名</label>
          <input id="username" v-model="username" type="text" required placeholder="请输入用户名">
          <i class="fas fa-user"></i>
        </div>
        <div class="form-group">
          <label for="password">密码</label>
          <input id="password" v-model="password" type="password" required placeholder="请输入密码">
          <i class="fas fa-lock"></i>
        </div>
        <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
          <i v-if="loading" class="fas fa-spinner fa-spin"></i>
          <i v-else class="fas fa-sign-in-alt"></i> {{ loading ? '登录中...' : '登录' }}
        </button>
        <div class="login-tips">
          <p>测试账号: admin / 123456</p>
          <p>测试账号: manager / 123456</p>
          <p>测试账号: cashier / 123456</p>
        </div>
      </form>
    </div>
  </div>
</template>
<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()
const username = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function handleLogin() {
  error.value = ''
  loading.value = true
  try {
    const ok = await auth.login(username.value, password.value)
    if (ok) {
      router.push('/dashboard')
    } else {
      error.value = '用户名或密码错误'
    }
  } catch (e) {
    error.value = e?.message || '登录失败，请检查网络连接'
  } finally {
    loading.value = false
  }
}
</script>
