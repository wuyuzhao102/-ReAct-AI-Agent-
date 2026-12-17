import { defineStore } from 'pinia'
import { getCurrentUser, login as loginApi, register as registerApi } from '../api/auth'

const TOKEN_KEY = 'coursemate_token'
const USER_KEY = 'coursemate_user'

function readStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: readStoredUser(),
    profileLoaded: false,
  }),
  getters: {
    isLoggedIn: (state) => Boolean(state.token),
    displayName: (state) => state.user?.displayName || state.user?.username || '同学',
    userId: (state) => state.user?.id ?? null,
    initial: (state) => {
      const name = state.user?.displayName || state.user?.username || '学'
      return name.slice(0, 1)
    },
  },
  actions: {
    setSession(token, user) {
      this.token = token || ''
      if (this.token) {
        localStorage.setItem(TOKEN_KEY, this.token)
      } else {
        localStorage.removeItem(TOKEN_KEY)
      }
      if (user) {
        this.user = user
        localStorage.setItem(USER_KEY, JSON.stringify(user))
      }
    },
    async login(form) {
      const data = await loginApi(form)
      const token = data?.token || data?.accessToken || ''
      if (!token) {
        throw new Error('登录响应缺少令牌，请稍后重试。')
      }
      const user = {
        id: data.userId ?? data.id ?? null,
        username: data.username || form.username,
        displayName: data.displayName || form.username,
      }
      this.setSession(token, user)
      this.profileLoaded = false
      // 登录响应按契约只保证返回 token 与 displayName；补拉一次 /api/auth/me 取得 userId，
      // 失败也不阻塞登录，后续由 AppShell 再尝试。
      await this.fetchProfile()
      return data
    },
    async register(form) {
      return registerApi(form)
    },
    async fetchProfile() {
      if (!this.token) return null
      try {
        const data = await getCurrentUser()
        if (data) {
          this.user = {
            id: data.id ?? data.userId ?? this.user?.id ?? null,
            username: data.username || this.user?.username || '',
            displayName: data.displayName || this.user?.displayName || data.username || '同学',
          }
          localStorage.setItem(USER_KEY, JSON.stringify(this.user))
          this.profileLoaded = true
        }
      } catch {
        // 令牌失效由 http 拦截器统一跳转；此处仅保留本地缓存的展示信息。
      }
      return this.user
    },
    logout() {
      this.token = ''
      this.user = null
      this.profileLoaded = false
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
    },
  },
})
