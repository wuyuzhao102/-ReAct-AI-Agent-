import axios from 'axios'
import { ElMessage } from 'element-plus'

const TOKEN_KEY = 'coursemate_token'

const service = axios.create({
  baseURL: '',
  timeout: 130000,
})

service.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

let redirecting = false

function redirectToLogin() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem('coursemate_user')
  if (redirecting || window.location.pathname === '/login') return
  redirecting = true
  const redirect = window.location.pathname + window.location.search
  window.location.replace(`/login?redirect=${encodeURIComponent(redirect)}`)
}

function toFriendlyMessage(status, payload) {
  if (payload && typeof payload.message === 'string' && payload.message.trim()) {
    return payload.message.trim()
  }
  if (status === 401) return '登录状态已失效，请重新登录。'
  if (status === 403) return '没有权限访问该资源。'
  if (status === 404) return '请求的内容不存在。'
  if (status >= 500) return '服务暂时不可用，请稍后重试。'
  return '请求失败，请检查网络后重试。'
}

service.interceptors.response.use(
  (response) => {
    if (response.config.responseType === 'blob') {
      return response
    }
    const payload = response.data
    // 兼容后端统一返回体 { code, message, data }
    if (payload && typeof payload === 'object' && 'code' in payload) {
      if (payload.code === 0) {
        return payload.data
      }
      const error = new Error(toFriendlyMessage(response.status, payload))
      error.code = payload.code
      error.payload = payload
      if (payload.code === 1001 || payload.code === 1003) {
        redirectToLogin()
      }
      return Promise.reject(error)
    }
    return payload
  },
  (error) => {
    const status = error.response?.status
    const payload = error.response?.data
    const message = toFriendlyMessage(status, payload)
    const wrapped = new Error(message)
    wrapped.code = payload?.code
    wrapped.status = status
    wrapped.payload = payload
    if (status === 401 || payload?.code === 1001 || payload?.code === 1003) {
      redirectToLogin()
    }
    return Promise.reject(wrapped)
  },
)

export function showError(error, fallback = '操作失败，请稍后重试') {
  const message = error?.message || fallback
  ElMessage.error({ message, grouping: true })
}

export default service
