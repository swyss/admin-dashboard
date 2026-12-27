// -----------------------------------------------------------------------------
// Classification helpers for weather and air quality values
// -----------------------------------------------------------------------------
import type { PollenSpecies } from '../types'

/** European Air Quality Index bands (EEA) with the official reference colours. */
export const AQI_BANDS = [
  { max: 20, color: '#50f0e6' },
  { max: 40, color: '#50ccaa' },
  { max: 60, color: '#f0e641' },
  { max: 80, color: '#ff5050' },
  { max: 100, color: '#960032' },
  { max: Infinity, color: '#7d2181' },
] as const

export function aqiBand(value: number): number {
  return AQI_BANDS.findIndex((b) => value <= b.max)
}

/**
 * Approximate pollen thresholds in grains/m³ [low, moderate, high, very high].
 * Trees, grasses and weeds differ in allergenic potency.
 */
const POLLEN_THRESHOLDS: Record<PollenSpecies, readonly [number, number, number, number]> = {
  alder: [1, 10, 50, 200],
  birch: [1, 10, 50, 200],
  olive: [1, 10, 50, 200],
  grass: [1, 5, 30, 100],
  mugwort: [1, 5, 15, 50],
  ragweed: [1, 5, 15, 50],
}

/** -1 unknown, 0 none, 1 low, 2 moderate, 3 high, 4 very high */
export function pollenLevel(species: PollenSpecies, value: number | null | undefined): number {
  if (value === null || value === undefined) return -1
  return POLLEN_THRESHOLDS[species].filter((limit) => value >= limit).length
}

/** WHO UV index categories. */
export const UV_SEGMENTS = [
  { key: 'low', from: 0, to: 3, color: '#4eb400' },
  { key: 'moderate', from: 3, to: 6, color: '#f7e400' },
  { key: 'high', from: 6, to: 8, color: '#f88700' },
  { key: 'veryHigh', from: 8, to: 11, color: '#d8001d' },
  { key: 'extreme', from: 11, to: 13, color: '#998cff' },
] as const

export type UvCategory = (typeof UV_SEGMENTS)[number]['key']

export function uvCategory(value: number): UvCategory {
  const v = Math.round(value)
  return (UV_SEGMENTS.find((s) => v < s.to) ?? UV_SEGMENTS[4]).key
}

/** Mean synodic month; reference new moon 2000-01-06 18:14 UTC. */
export const SYNODIC_MONTH = 29.530588853

export function moonAge(date: Date): number {
  const days = (date.getTime() - Date.UTC(2000, 0, 6, 18, 14)) / 86_400_000
  return ((days % SYNODIC_MONTH) + SYNODIC_MONTH) % SYNODIC_MONTH
}

/** Barometric tendency over three hours (WMO: steady within ±1 hPa). */
export function pressureTendency(change: number | null): 'rising' | 'falling' | 'steady' | null {
  if (change === null || !Number.isFinite(change)) return null
  if (change >= 1) return 'rising'
  if (change <= -1) return 'falling'
  return 'steady'
}
