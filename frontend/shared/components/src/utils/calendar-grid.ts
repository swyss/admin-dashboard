import type { CalendarEventInput } from '../types'

// -----------------------------------------------------------------------------
// Local-time date helpers for the calendar component (no external date lib)
// -----------------------------------------------------------------------------
const DAY_MS = 86_400_000

export const toDate = (v: string | Date): Date => (v instanceof Date ? v : new Date(v))

export function startOfDay(d: Date): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate())
}

export function addDays(d: Date, days: number): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate() + days)
}

export function sameDay(a: Date, b: Date): boolean {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate()
}

/** Local ISO date (YYYY-MM-DD) without timezone shifting. */
export function dayKey(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export function startOfWeek(d: Date, weekStart: 0 | 1): Date {
  const day = startOfDay(d)
  return addDays(day, -((day.getDay() - weekStart + 7) % 7))
}

/** 6 x 7 grid starting at the week that contains the 1st of the month. */
export function monthGrid(focus: Date, weekStart: 0 | 1): Date[][] {
  const first = startOfWeek(new Date(focus.getFullYear(), focus.getMonth(), 1), weekStart)
  return Array.from({ length: 6 }, (_, w) => Array.from({ length: 7 }, (_, d) => addDays(first, w * 7 + d)))
}

export function visibleRange(focus: Date, view: 'month' | 'week' | 'agenda', weekStart: 0 | 1, agendaDays = 14) {
  if (view === 'month') {
    const grid = monthGrid(focus, weekStart)
    return { start: grid[0]![0]!, end: addDays(grid[5]![6]!, 1) }
  }
  if (view === 'week') {
    const start = startOfWeek(focus, weekStart)
    return { start, end: addDays(start, 7) }
  }
  const start = startOfDay(focus)
  return { start, end: addDays(start, agendaDays) }
}

export interface PlacedEvent extends CalendarEventInput {
  startDate: Date
  endDate: Date
}

/** Events overlapping a given day; all-day events first, then by start time. */
interface Placed {
  allDay: boolean
  startDate: Date
  endDate: Date
}

export function eventsOnDay<T extends Placed = PlacedEvent>(events: readonly T[], day: Date): T[] {
  const from = startOfDay(day).getTime()
  const to = from + DAY_MS
  return events
    .filter((e) => e.startDate.getTime() < to && e.endDate.getTime() > from)
    .sort((a, b) => Number(b.allDay) - Number(a.allDay) || a.startDate.getTime() - b.startDate.getTime())
}

export function placeEvents(events: readonly CalendarEventInput[]): PlacedEvent[] {
  return events
    .map((e) => {
      const startDate = toDate(e.start)
      let endDate = toDate(e.end)
      // Guard against zero/negative durations from upstream data
      if (endDate.getTime() <= startDate.getTime()) endDate = new Date(startDate.getTime() + (e.allDay ? DAY_MS : 1_800_000))
      return { ...e, startDate, endDate }
    })
    .filter((e) => !Number.isNaN(e.startDate.getTime()))
}

export interface TimedLayout<T extends Placed = PlacedEvent> {
  event: T
  top: number // fraction of visible hours [0..1]
  height: number
  column: number
  columns: number
}

/**
 * Lays out timed events of one day in non-overlapping columns
 * (greedy interval partitioning per overlap cluster).
 */
export function layoutDay<T extends Placed = PlacedEvent>(
  events: readonly T[],
  day: Date,
  fromHour: number,
  toHour: number,
): TimedLayout<T>[] {
  const dayStart = startOfDay(day).getTime()
  const rangeStart = dayStart + fromHour * 3_600_000
  const rangeEnd = dayStart + toHour * 3_600_000
  const span = rangeEnd - rangeStart
  const timed = events
    .filter((e) => !e.allDay && e.startDate.getTime() < rangeEnd && e.endDate.getTime() > rangeStart)
    .sort((a, b) => a.startDate.getTime() - b.startDate.getTime() || b.endDate.getTime() - a.endDate.getTime())

  const result: TimedLayout<T>[] = []
  let cluster: TimedLayout<T>[] = []
  let columnsEnd: number[] = []
  let clusterEnd = -Infinity

  const flush = () => {
    for (const item of cluster) item.columns = columnsEnd.length
    result.push(...cluster)
    cluster = []
    columnsEnd = []
  }

  for (const event of timed) {
    const s = Math.max(event.startDate.getTime(), rangeStart)
    const e = Math.min(event.endDate.getTime(), rangeEnd)
    if (s >= clusterEnd) flush()
    let column = columnsEnd.findIndex((end) => end <= s)
    if (column === -1) {
      column = columnsEnd.length
      columnsEnd.push(e)
    } else {
      columnsEnd[column] = e
    }
    clusterEnd = Math.max(clusterEnd, e)
    cluster.push({ event, top: (s - rangeStart) / span, height: Math.max((e - s) / span, 0.045), column, columns: 1 })
  }
  flush()
  return result
}
