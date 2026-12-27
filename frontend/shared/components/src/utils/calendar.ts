import type { ActivityDatum } from '../types'

export interface CalendarCell {
  date: string
  count: number
  level: number
  inRange: boolean
}

const DAY_MS = 86_400_000

const parseUtc = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number)
  return Date.UTC(y!, (m ?? 1) - 1, d ?? 1)
}
const toIso = (ms: number) => new Date(ms).toISOString().slice(0, 10)

/**
 * Builds a column-major week grid (columns = weeks, rows = weekdays) covering
 * all data. weekStart: 0 = Sunday, 1 = Monday.
 */
export function buildCalendar(
  data: readonly ActivityDatum[],
  levels: number,
  weekStart: 0 | 1 = 1,
): { weeks: CalendarCell[][]; max: number } {
  if (data.length === 0) return { weeks: [], max: 0 }
  const counts = new Map<string, number>()
  for (const d of data) counts.set(d.date, (counts.get(d.date) ?? 0) + d.count)

  const sorted = [...counts.keys()].sort()
  const first = parseUtc(sorted[0]!)
  const last = parseUtc(sorted[sorted.length - 1]!)
  const max = Math.max(...counts.values())

  // Align grid start to the configured first weekday
  const offset = (new Date(first).getUTCDay() - weekStart + 7) % 7
  const start = first - offset * DAY_MS

  const weeks: CalendarCell[][] = []
  for (let t = start; t <= last; t += 7 * DAY_MS) {
    const week: CalendarCell[] = []
    for (let d = 0; d < 7; d++) {
      const ms = t + d * DAY_MS
      const date = toIso(ms)
      const count = counts.get(date) ?? 0
      week.push({ date, count, level: levelFor(count, max, levels), inRange: ms >= first && ms <= last })
    }
    weeks.push(week)
  }
  return { weeks, max }
}

/** 0 = no activity, 1..levels-1 = quantised by share of max. */
export function levelFor(count: number, max: number, levels: number): number {
  if (count <= 0 || max <= 0) return 0
  return Math.min(levels - 1, Math.max(1, Math.ceil((count / max) * (levels - 1))))
}
