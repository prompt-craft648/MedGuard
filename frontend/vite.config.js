import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import basicSsl from '@vitejs/plugin-basic-ssl'
import tailwindcss from '@tailwindcss/vite'

const apiTarget = process.env.VITE_API_TARGET || 'http://127.0.0.1:8000'

export default defineConfig({
  // basicSsl() provides a self-signed HTTPS cert so LAN mobile browsers allow camera getUserMedia()
  plugins: [vue(), tailwindcss(), basicSsl()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  optimizeDeps: {
    exclude: ['zxing-wasm'],
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes('node_modules')) return undefined
          const normalized = id.replace(/\\/g, '/')
          if (
            normalized.includes('/node_modules/html5-qrcode/') ||
            normalized.includes('/node_modules/zxing-wasm/')
          ) {
            return 'scanner'
          }
          if (
            normalized.includes('/node_modules/vue/') ||
            normalized.includes('/node_modules/@vue/') ||
            normalized.includes('/node_modules/vue-router/')
          ) {
            return 'vue'
          }
          if (
            normalized.includes('/node_modules/reka-ui/') ||
            normalized.includes('/node_modules/@floating-ui/') ||
            normalized.includes('/node_modules/@internationalized/') ||
            normalized.includes('/node_modules/@vueuse/') ||
            normalized.includes('/node_modules/lucide-vue-next/') ||
            normalized.includes('/node_modules/vue-sonner/') ||
            normalized.includes('/node_modules/clsx/') ||
            normalized.includes('/node_modules/tailwind-merge/') ||
            normalized.includes('/node_modules/class-variance-authority/')
          ) {
            return 'ui-vendor'
          }
          return undefined
        },
      },
    },
  },
  server: {
    host: true,
    port: 5173,
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true,
      },
    },
  },
})
