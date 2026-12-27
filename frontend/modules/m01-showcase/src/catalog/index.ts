import { customEntries } from './custom'
import type { CatalogEntry, CatalogSource } from './types'
import { vueEntries } from './vue'
import { vuetifyEntries } from './vuetify'

export * from './types'

export const catalog: readonly CatalogEntry[] = [...customEntries, ...vueEntries, ...vuetifyEntries]

/** Category order in the navigation */
export const CATEGORY_ORDER = [
  'customCore',
  'customExtended',
  'customOperations',
  'customProcess',
  'customSmartHome',
  'customCalendar',
  'customHome',
  'customWeather',
  'customInfrastructure',
  'customRelationship',
  'customAutomation',
  'customDocuments',
  'vue',
  'layout',
  'containment',
  'navigation',
  'forms',
  'buttons',
  'data',
  'feedback',
  'media',
  'utilities',
] as const

export function findEntry(source: string, name: string): CatalogEntry | undefined {
  return catalog.find((e) => e.source === (source as CatalogSource) && e.name === name)
}
