import type { Role } from '@app/api'
import type { RouteRecordRaw } from 'vue-router'

/** Locale messages per language, e.g. { de: {...}, en: {...} } */
export type LocaleMessages = Record<string, Record<string, unknown>>

/**
 * Contract every feature module implements. The shell discovers modules via
 * the registry and mounts their routes below `/<id>`.
 */
export interface AppModule {
  /** URL-safe identifier, also used as route prefix and i18n namespace */
  id: string
  /** Sort order in navigation (module 0 first) */
  order: number
  /** i18n key for the navigation title */
  titleKey: string
  /** Material Design Icon, e.g. 'mdi-view-dashboard' */
  icon: string
  routes: RouteRecordRaw[]
  /** Messages are merged under the module id namespace */
  messages?: LocaleMessages
  /** Restrict access to specific roles (default: all authenticated users) */
  roles?: Role[]
}

const ID_PATTERN = /^[a-z][a-z0-9-]{1,40}$/

/** Identity helper for type inference plus fail-fast validation. */
export function defineAppModule(module: AppModule): AppModule {
  if (!ID_PATTERN.test(module.id)) throw new Error(`Invalid module id "${module.id}"`)
  if (module.routes.length === 0) throw new Error(`Module "${module.id}" has no routes`)
  return module
}

export function validateModules(modules: readonly AppModule[]): AppModule[] {
  const ids = new Set<string>()
  for (const m of modules) {
    if (ids.has(m.id)) throw new Error(`Duplicate module id "${m.id}"`)
    ids.add(m.id)
  }
  return [...modules].sort((a, b) => a.order - b.order)
}
