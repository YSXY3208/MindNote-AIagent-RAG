/**
 * 统一 API 请求工具模块
 * 消除各组件中重复的 getHeaders() / getAuthToken() 定义
 */
import { useUserStore } from '../store/user'

/** 从 Pinia store 获取 token（单一数据源） */
export function getAuthToken() {
  const userStore = useUserStore()
  return userStore.token || localStorage.getItem('jwt_token') || ''
}

/** 构建带认证的请求头 */
export function getHeaders(extra = {}) {
  return {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${getAuthToken()}`,
    ...extra,
  }
}

/** 从 cookie 中获取 CSRF token */
export function getCsrfToken() {
  const cookieValue = document.cookie
    .split('; ')
    .find(row => row.startsWith('csrftoken='))
    ?.split('=')[1]
  return cookieValue || ''
}

/**
 * 统一 fetch 封装 —— 自动添加认证头、处理 401 跳转
 * @param {string} url - 请求地址
 * @param {object} options - fetch options（method, body, headers 等）
 * @returns {Promise<object>} 解析后的 JSON
 */
export async function apiRequest(url, options = {}) {
  const headers = getHeaders(options.headers || {})
  const config = { ...options, headers }

  // 如果 body 是对象，自动 JSON 序列化
  if (config.body && typeof config.body === 'object' && !(config.body instanceof FormData)) {
    config.body = JSON.stringify(config.body)
  }

  const res = await fetch(url, config)

  // 401 → 清除登录状态，跳转登录页
  if (res.status === 401) {
    const userStore = useUserStore()
    userStore.token = ''
    userStore.isLogin = false
    localStorage.removeItem('jwt_token')
    window.location.href = '/login'
    throw new Error('登录已过期，请重新登录')
  }

  return res
}
