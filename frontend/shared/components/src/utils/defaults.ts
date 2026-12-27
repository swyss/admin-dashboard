import type { Component } from 'vue'

export type ComponentDefaultMap = Record<string, Record<string, boolean | number | string>>

interface PropOptions {
  type?: unknown
  required?: boolean
  default?: unknown
}

/** Built-in defaults before the first override, per component definition and prop */
const ORIGINALS = new WeakMap<object, Map<string, unknown>>()

function propsOf(component: Component | undefined): Record<string, PropOptions | unknown> | null {
  const props = (component as { props?: unknown } | undefined)?.props
  return props && typeof props === 'object' && !Array.isArray(props) ? (props as Record<string, PropOptions | unknown>) : null
}

function accepts(type: unknown, value: unknown): boolean {
  const types = Array.isArray(type) ? type : [type]
  return types.some(
    (t) =>
      (t === Number && typeof value === 'number' && Number.isFinite(value)) ||
      (t === String && typeof value === 'string') ||
      (t === Boolean && typeof value === 'boolean'),
  )
}

/** Props of a component that can take a global scalar default (not required, scalar type). */
export function configurableProps(component: Component | undefined): string[] {
  const props = propsOf(component)
  if (!props) return []
  return Object.entries(props)
    .filter(([, opt]) => {
      if (!opt || typeof opt !== 'object') return false
      const o = opt as PropOptions
      return !o.required && (accepts(o.type, 0) || accepts(o.type, '') || accepts(o.type, true))
    })
    .map(([key]) => key)
}

/** The component's own default of a prop (before any global override); functions are reported as undefined. */
export function builtInDefault(component: Component | undefined, prop: string): unknown {
  const props = propsOf(component)
  if (!props) return undefined
  const saved = ORIGINALS.get(props)
  const value = saved?.has(prop) ? saved.get(prop) : (props[prop] as PropOptions | undefined)?.default
  return typeof value === 'function' ? undefined : value
}

/**
 * Sets global default values for component props (settings page).
 *
 * Replaces the `default` of the prop options in the component definitions. It
 * must run before a component is rendered for the first time: Vue caches the
 * normalized props per application. Only declared, optional props with a
 * matching scalar type are changed. Returns the applied `Component.prop` keys.
 */
export function applyComponentDefaults(registry: Record<string, Component>, defaults: ComponentDefaultMap): string[] {
  const applied: string[] = []
  for (const [name, values] of Object.entries(defaults)) {
    const props = propsOf(registry[name])
    if (!props) continue
    for (const [prop, value] of Object.entries(values)) {
      const options = props[prop]
      if (!options || typeof options !== 'object') continue
      const o = options as PropOptions
      if (o.required || !accepts(o.type, value)) continue
      let saved = ORIGINALS.get(props)
      if (!saved) ORIGINALS.set(props, (saved = new Map()))
      if (!saved.has(prop)) saved.set(prop, o.default)
      props[prop] = { ...o, default: value }
      applied.push(`${name}.${prop}`)
    }
  }
  return applied
}
