import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')

  const backendUrl =
    env.VITE_BACKEND_URL || 'http://127.0.0.1:5000'

  return {
    devtools: {
      apply: 'serve',
    },

    plugins: [vue()],

    server: {
      host: '127.0.0.1',

      port: 5173,

      proxy: {
        // REST API 请求代理
        '/api': {
          target: backendUrl,
          changeOrigin: true,
        },

        // WebSocket 实时通信代理
        '/ws': {
          target: backendUrl,
          changeOrigin: true,
          ws: true,
        },
      },
    },
  }
})