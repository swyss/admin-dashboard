import type { Component } from 'vue'

export type CatalogSource = 'custom' | 'vuetify' | 'vue'

export interface PropControl {
  key: string
  type: 'number' | 'slider' | 'boolean' | 'select' | 'text' | 'color'
  min?: number
  max?: number
  step?: number
  options?: readonly (string | number | boolean)[]
}

export interface CustomDescriptor {
  /** Editable props with their initial values */
  controls: PropControl[]
  defaults: Record<string, unknown>
  /** Non-editable props (e.g. data arrays); rendered as bound variables in the snippet */
  fixed?: Record<string, unknown>
  /** v-model binding (prop name modelValue) and its initial value */
  model?: unknown
  /**
   * Maps editor values into nested props (e.g. weather.condition). Keys
   * returned in `nested` are excluded from the generated snippet attributes.
   */
  compose?: (values: Record<string, unknown>, fixed: Record<string, unknown>) => Record<string, unknown>
  nested?: readonly string[]
  /** Random walk simulation for a numeric prop */
  simulate?: { key: string; min: number; max: number; step: number }
}

export interface CatalogEntry {
  source: CatalogSource
  name: string
  category: string
  labs?: boolean
  docsUrl?: string
  load: () => Promise<Component>
  loadSource?: () => Promise<string>
  custom?: CustomDescriptor & { component: Component }
}

/** VBtnToggle -> btn-toggle (Vuetify docs slug) */
export function toKebab(name: string): string {
  return name
    .replace(/([a-z0-9])([A-Z])/g, '$1-$2')
    .replace(/([A-Z])([A-Z][a-z])/g, '$1-$2')
    .toLowerCase()
}
