import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

const BACKEND = process.env.BACKEND_URL ?? 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      // Same-origin API access: no CORS needed, cookies stay SameSite=Strict.
      '/api': { target: BACKEND, changeOrigin: false },
    },
  },
  preview: {
    port: 4173,
    proxy: { '/api': { target: BACKEND, changeOrigin: false } },
  },
  build: {
    sourcemap: true,
    chunkSizeWarningLimit: 1500,
    rolldownOptions: {
      output: {
        advancedChunks: {
          groups: [
            { name: 'vuetify', test: /node_modules[\\/]vuetify/ },
            { name: 'vendor', test: /node_modules[\\/](vue|@vue|vue-router|pinia|vue-i18n|@intlify)[\\/]/ },
          ],
        },
      },
    },
  },
  test: {
    environment: 'jsdom',
    include: ['test/**/*.test.ts'],
    server: { deps: { inline: ['vuetify'] } },
    setupFiles: ['@app/tooling/vitest.setup'],
    css: false,
  },
})
