import type { SmartDeviceKind, SmartVendor } from '../types'

/** Colour helpers for light controls (hue 0..360, saturation/value 0..1). */
export function hsvToHex(h: number, s: number, v = 1): string {
  const f = (n: number) => {
    const k = (n + h / 60) % 6
    return v - v * s * Math.max(0, Math.min(k, 4 - k, 1))
  }
  return `#${[f(5), f(3), f(1)].map((c) => Math.round(c * 255).toString(16).padStart(2, '0')).join('')}`
}

export function hexToHsv(hex: string): { h: number; s: number; v: number } {
  const n = /^#?([0-9a-f]{6})$/i.exec(hex)?.[1] ?? 'ffffff'
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(n.slice(i, i + 2), 16) / 255) as [number, number, number]
  const max = Math.max(r, g, b)
  const d = max - Math.min(r, g, b)
  let h = 0
  if (d > 0) {
    if (max === r) h = ((g - b) / d) % 6
    else if (max === g) h = (b - r) / d + 2
    else h = (r - g) / d + 4
  }
  return { h: (h * 60 + 360) % 360, s: max === 0 ? 0 : d / max, v: max }
}

/** Approximate colour of white light at a colour temperature (for previews and slider tracks). */
export function kelvinToHex(kelvin: number): string {
  const t = Math.max(1000, Math.min(40000, kelvin)) / 100
  const r = t <= 66 ? 255 : 329.698727446 * (t - 60) ** -0.1332047592
  const g = t <= 66 ? 99.4708025861 * Math.log(t) - 161.1195681661 : 288.1221695283 * (t - 60) ** -0.0755148492
  const b = t >= 66 ? 255 : t <= 19 ? 0 : 138.5177312231 * Math.log(t - 10) - 305.0447927307
  return `#${[r, g, b].map((c) => Math.round(Math.max(0, Math.min(255, c))).toString(16).padStart(2, '0')).join('')}`
}

export const KIND_ICONS: Record<SmartDeviceKind, string> = {
  light: 'mdi-lightbulb-outline',
  switch: 'mdi-toggle-switch-outline',
  plug: 'mdi-power-socket-eu',
  sensor: 'mdi-motion-sensor',
  thermostat: 'mdi-thermostat',
  lock: 'mdi-lock-outline',
  shade: 'mdi-blinds',
  camera: 'mdi-cctv',
  doorbell: 'mdi-doorbell-video',
  display: 'mdi-monitor',
  other: 'mdi-devices',
}

/** Vendor names as text only (no logos or trademarks as graphics) */
export const VENDOR_NAMES: Record<SmartVendor, string> = {
  hue: 'Philips Hue',
  smartthings: 'SmartThings',
  google: 'Google Nest',
  demo: 'Demo',
}
