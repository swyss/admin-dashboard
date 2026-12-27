// Shared Vite/Vitest configuration for frontend workspace packages.
// Library builds keep framework and workspace dependencies external so every
// package can be built and tested in isolation.
import vue from '@vitejs/plugin-vue'
import { resolve } from 'node:path'
import { defineConfig, type ViteUserConfig } from 'vitest/config'

const EXTERNAL = [/^vue($|\/)/, /^vuetify($|\/)/, /^vue-router/, /^vue-i18n/, /^pinia/, /^@app\//, /^d3-/, /^bwip-js/]

export function createLibConfig(packageDir: string, name: string): ViteUserConfig {
  return defineConfig({
    plugins: [vue()],
    build: {
      lib: {
        entry: resolve(packageDir, 'src/index.ts'),
        name,
        formats: ['es'],
        fileName: 'index',
      },
      outDir: resolve(packageDir, 'dist'),
      emptyOutDir: true,
      sourcemap: true,
      rolldownOptions: { external: EXTERNAL },
    },
    test: {
      environment: 'jsdom',
      globals: false,
      include: ['src/**/*.test.ts', 'test/**/*.test.ts'],
      setupFiles: [resolve(import.meta.dirname, 'vitest.setup.ts')],
      server: { deps: { inline: ['vuetify'] } },
      css: false,
    },
  })
}
