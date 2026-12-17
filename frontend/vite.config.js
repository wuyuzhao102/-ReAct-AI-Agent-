import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 开发期只通过 Vite 代理访问 Java 业务层，前端代码统一使用 /api 前缀。
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8080',
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
  },
})
