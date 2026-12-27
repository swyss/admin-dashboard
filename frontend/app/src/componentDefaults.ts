import type { ComponentDefaults } from '@app/api'
import { api } from '@app/core'

let loaded: Promise<void> | null = null

/**
 * Loads the component defaults of the settings page once per page load and
 * applies them before the first module renders (see applyComponentDefaults).
 * Failures are ignored: the components keep their built-in defaults.
 */
export function ensureComponentDefaults(): Promise<void> {
  loaded ??= (async () => {
    try {
      const defaults = await api<ComponentDefaults>('/settings/components')
      if (Object.keys(defaults).length === 0) return
      const { applyComponentDefaults, components } = await import('@app/components')
      applyComponentDefaults(components, defaults)
    } catch {
      loaded = null // retry at the next navigation (e.g. after a network error)
    }
  })()
  return loaded
}
