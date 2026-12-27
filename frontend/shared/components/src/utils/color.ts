import type { Zone } from '../types'

// RGB fallbacks used when rendered outside a Vuetify theme.
const THEME_FALLBACKS: Record<string, string> = {
  primary: '25, 118, 210',
  secondary: '72, 169, 166',
  success: '76, 175, 80',
  info: '33, 150, 243',
  warning: '251, 140, 0',
  error: '176, 0, 32',
  surface: '255, 255, 255',
  background: '255, 255, 255',
  'on-surface': '0, 0, 0',
  'on-background': '0, 0, 0',
  'surface-variant': '66, 66, 66',
  'on-surface-variant': '238, 238, 238',
}

/**
 * Resolves Vuetify theme color names to CSS (theme aware) and passes through
 * any other CSS color. Falls back to sensible defaults outside Vuetify.
 */
export function resolveColor(color: string | undefined, fallback = 'currentColor'): string {
  if (!color) return fallback
  const fallbackRgb = THEME_FALLBACKS[color]
  if (fallbackRgb) return `rgb(var(--v-theme-${color}, ${fallbackRgb}))`
  return color
}

export function zoneColor(zones: readonly Zone[] | undefined, value: number, fallback: string): string {
  const zone = zones?.find((z) => value >= z.from && value <= z.to)
  return resolveColor(zone?.color ?? fallback)
}

export type ColorStop = readonly [offset: number, color: readonly [number, number, number]]

export const COLOR_SCALES = {
  'blue-red': [
    [0, [33, 102, 172]],
    [0.5, [247, 247, 247]],
    [1, [178, 24, 43]],
  ],
  viridis: [
    [0, [68, 1, 84]],
    [0.25, [59, 82, 139]],
    [0.5, [33, 145, 140]],
    [0.75, [94, 201, 98]],
    [1, [253, 231, 37]],
  ],
  thermal: [
    [0, [30, 136, 229]],
    [0.4, [67, 160, 71]],
    [0.7, [251, 140, 0]],
    [1, [229, 57, 53]],
  ],
  'green-red': [
    [0, [26, 152, 80]],
    [0.5, [254, 224, 139]],
    [1, [215, 48, 39]],
  ],
} as const satisfies Record<string, readonly ColorStop[]>

export type ColorScaleName = keyof typeof COLOR_SCALES

/** Linear interpolation across color stops; t in [0, 1]. */
export function interpolateColor(stops: readonly ColorStop[], t: number): string {
  const x = Math.min(1, Math.max(0, t))
  for (let i = 1; i < stops.length; i++) {
    const [o1, c1] = stops[i - 1]!
    const [o2, c2] = stops[i]!
    if (x <= o2) {
      const f = o2 === o1 ? 0 : (x - o1) / (o2 - o1)
      const ch = (k: 0 | 1 | 2) => Math.round(c1[k] + (c2[k] - c1[k]) * f)
      return `rgb(${ch(0)}, ${ch(1)}, ${ch(2)})`
    }
  }
  const last = stops[stops.length - 1]![1]
  return `rgb(${last[0]}, ${last[1]}, ${last[2]})`
}
