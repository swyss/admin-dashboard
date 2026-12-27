import type { Component } from 'vue'
import type { CatalogEntry } from './types'

const demos = import.meta.glob<{ default: Component }>('../demos/vue/*.vue')
const sources = import.meta.glob<string>('../demos/vue/*.vue', { query: '?raw', import: 'default' })

export const VUE_BUILT_INS = ['Transition', 'TransitionGroup', 'KeepAlive', 'Teleport', 'Suspense'] as const

export const vueEntries: CatalogEntry[] = VUE_BUILT_INS.map((name) => {
  const path = `../demos/vue/${name}.vue`
  const load = demos[path]
  const loadSource = sources[path]
  if (!load || !loadSource) throw new Error(`Missing demo for ${name}`)
  return {
    source: 'vue',
    name,
    category: 'vue',
    docsUrl: `https://vuejs.org/guide/built-ins/${name.replace(/([a-z])([A-Z])/g, '$1-$2').toLowerCase()}.html`,
    load: async () => (await load()).default,
    loadSource,
  }
})
