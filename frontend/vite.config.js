import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    host: '0.0.0.0',
    port: 8080,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://courier.localhost:8000',
        changeOrigin: true
      },
      '/assets': {
        target: 'http://courier.localhost:8000',
        changeOrigin: true
      },
      '/files': {
        target: 'http://courier.localhost:8000',
        changeOrigin: true
      }
    }
  }
})
