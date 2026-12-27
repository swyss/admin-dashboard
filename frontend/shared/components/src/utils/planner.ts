import type {
  PlannerEvent,
  PlannerEventDraft,
  PlannerEventPayload,
  PlannerRecurrence,
  PlannerTodo,
  PlannerView,
  PlannerWeekday,
} from '../types'
import { addDays, dayKey, monthGrid, startOfDay, startOfWeek } from './calendar-grid'

// -----------------------------------------------------------------------------
// Parsing and formatting (local wall time, no external date library)
// -----------------------------------------------------------------------------
const DATE_ONLY = /^(\d{4})-(\d{2})-(\d{2})$/
const TIME = /^([01]\d|2[0-3]):([0-5]\d)$/
export const WEEKDAYS: readonly PlannerWeekday[] = ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU']

/** `YYYY-MM-DD` becomes local midnight (Date() would read it as UTC). */
export function parseMoment(value: string | Date): Date {
  if (value instanceof Date) return value
  const m = DATE_ONLY.exec(value)
  return m ? new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])) : new Date(value)
}

export function isValidDay(value: string): boolean {
  const m = DATE_ONLY.exec(value)
  if (!m) return false
  const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]))
  return dayKey(d) === value
}

export const timeKey = (d: Date) => `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`

/** Local date and time as ISO 8601 with the local UTC offset, e.g. 2027-01-05T18:00:00+01:00. */
export function toOffsetIso(d: Date): string {
  const offset = -d.getTimezoneOffset()
  const sign = offset >= 0 ? '+' : '-'
  const abs = Math.abs(offset)
  const zone = `${sign}${String(Math.floor(abs / 60)).padStart(2, '0')}:${String(abs % 60).padStart(2, '0')}`
  return `${dayKey(d)}T${timeKey(d)}:${String(d.getSeconds()).padStart(2, '0')}${zone}`
}

function combine(day: string, time: string): Date {
  const d = parseMoment(day)
  const [h, m] = time.split(':').map(Number)
  return new Date(d.getFullYear(), d.getMonth(), d.getDate(), h ?? 0, m ?? 0)
}

// -----------------------------------------------------------------------------
// Visible range and placement
// -----------------------------------------------------------------------------
export interface PlacedPlannerEvent extends PlannerEvent {
  startDate: Date
  endDate: Date
}

export function planRange(focus: Date, view: PlannerView, weekStart: 0 | 1, agendaDays = 14): { start: Date; end: Date } {
  if (view === 'month') {
    const grid = monthGrid(focus, weekStart)
    return { start: grid[0]![0]!, end: addDays(grid[5]![6]!, 1) }
  }
  if (view === 'week') {
    const start = startOfWeek(focus, weekStart)
    return { start, end: addDays(start, 7) }
  }
  const start = startOfDay(focus)
  return { start, end: addDays(start, view === 'day' ? 1 : agendaDays) }
}

export function placePlanner(events: readonly PlannerEvent[]): PlacedPlannerEvent[] {
  return events
    .map((e) => {
      const startDate = parseMoment(e.start)
      let endDate = parseMoment(e.end)
      if (endDate.getTime() <= startDate.getTime()) endDate = new Date(startDate.getTime() + (e.allDay ? 86_400_000 : 1_800_000))
      return { ...e, startDate, endDate }
    })
    .filter((e) => !Number.isNaN(e.startDate.getTime()))
}

const PRIORITY_RANK = { high: 0, medium: 1, low: 2 } as const
const byPriority = (a: PlannerTodo, b: PlannerTodo) =>
  Number(a.done) - Number(b.done) ||
  (a.priority ? PRIORITY_RANK[a.priority] : 3) - (b.priority ? PRIORITY_RANK[b.priority] : 3) ||
  a.text.localeCompare(b.text)

export function todosOnDay(todos: readonly PlannerTodo[], day: Date): PlannerTodo[] {
  const key = dayKey(day)
  return todos.filter((t) => t.due === key).sort(byPriority)
}

export interface TodoGroups {
  overdue: PlannerTodo[]
  today: PlannerTodo[]
  upcoming: PlannerTodo[]
  done: PlannerTodo[]
}

/** Open todos split into overdue / today / upcoming; finished ones separately. */
export function groupTodos(todos: readonly PlannerTodo[], today: Date): TodoGroups {
  const key = dayKey(today)
  const open = [...todos].filter((t) => !t.done).sort((a, b) => a.due.localeCompare(b.due) || byPriority(a, b))
  return {
    overdue: open.filter((t) => t.due < key),
    today: open.filter((t) => t.due === key),
    upcoming: open.filter((t) => t.due > key),
    done: todos.filter((t) => t.done),
  }
}

// -----------------------------------------------------------------------------
// Editor drafts
// -----------------------------------------------------------------------------
/** New appointment starting at `start` (rounded to 15 min); all-day if no time is given. */
export function newDraft(start: Date, allDay = false, durationMinutes = 60): PlannerEventDraft {
  const rounded = new Date(start)
  rounded.setMinutes(Math.round(rounded.getMinutes() / 15) * 15, 0, 0)
  const end = new Date(rounded.getTime() + durationMinutes * 60_000)
  return {
    title: '',
    allDay,
    startDate: dayKey(rounded),
    startTime: timeKey(rounded),
    endDate: allDay ? dayKey(rounded) : dayKey(end),
    endTime: timeKey(end),
    location: '',
    description: '',
    color: '',
    repeat: null,
  }
}

/** Draft from a stored appointment (all-day end converted to the inclusive last day). */
export function draftFromEvent(event: PlannerEvent & { repeat?: PlannerRecurrence | null }): PlannerEventDraft {
  const start = parseMoment(event.start)
  const end = parseMoment(event.end)
  return {
    title: event.title,
    allDay: event.allDay,
    startDate: dayKey(start),
    startTime: event.allDay ? '09:00' : timeKey(start),
    endDate: dayKey(event.allDay ? addDays(end, -1) : end),
    endTime: event.allDay ? '10:00' : timeKey(end),
    location: event.location ?? '',
    description: event.description ?? '',
    color: event.color ?? '',
    repeat: event.repeat ? { ...event.repeat, weekdays: event.repeat.weekdays ? [...event.repeat.weekdays] : null } : null,
  }
}

export type DraftError = 'title' | 'date' | 'time' | 'order' | 'until' | 'weekdays' | null

export function validateDraft(d: PlannerEventDraft): DraftError {
  if (!d.title.trim()) return 'title'
  if (!isValidDay(d.startDate) || !isValidDay(d.endDate)) return 'date'
  if (!d.allDay && (!TIME.test(d.startTime) || !TIME.test(d.endTime))) return 'time'
  if (d.allDay ? d.endDate < d.startDate : combine(d.endDate, d.endTime) <= combine(d.startDate, d.startTime)) return 'order'
  if (d.repeat?.until && (!isValidDay(d.repeat.until) || d.repeat.until < d.startDate)) return 'until'
  if (d.repeat?.freq === 'weekly' && d.repeat.weekdays && d.repeat.weekdays.length === 0) return 'weekdays'
  return null
}

export function draftToPayload(d: PlannerEventDraft): PlannerEventPayload {
  const repeat = d.repeat
    ? {
        freq: d.repeat.freq,
        interval: Math.max(1, Math.min(99, Math.round(d.repeat.interval || 1))),
        until: d.repeat.until || null,
        count: d.repeat.until ? null : d.repeat.count || null,
        weekdays: d.repeat.freq === 'weekly' && d.repeat.weekdays?.length ? WEEKDAYS.filter((w) => d.repeat!.weekdays!.includes(w)) : null,
      }
    : null
  return {
    title: d.title.trim(),
    allDay: d.allDay,
    start: d.allDay ? d.startDate : toOffsetIso(combine(d.startDate, d.startTime)),
    end: d.allDay ? dayKey(addDays(parseMoment(d.endDate), 1)) : toOffsetIso(combine(d.endDate, d.endTime)),
    location: d.location.trim(),
    description: d.description,
    color: d.color || null,
    repeat,
  }
}

// -----------------------------------------------------------------------------
// Recurrence summary
// -----------------------------------------------------------------------------
export interface RecurrenceLabels {
  daily: string
  weekly: string
  monthly: string
  yearly: string
  every: string
  on: string
  until: string
  times: string
}

export const RECURRENCE_LABELS_EN: RecurrenceLabels = {
  daily: 'daily',
  weekly: 'weekly',
  monthly: 'monthly',
  yearly: 'yearly',
  every: 'every {n} {unit}',
  on: 'on {days}',
  until: 'until {date}',
  times: '{n} times',
}

/** Short human-readable summary, e.g. "weekly on Mo, We until 31.03.2027". */
export function describeRecurrence(
  r: PlannerRecurrence,
  locale: string | undefined,
  labels: RecurrenceLabels = RECURRENCE_LABELS_EN,
  units: Record<PlannerRecurrence['freq'], string> = { daily: 'days', weekly: 'weeks', monthly: 'months', yearly: 'years' },
): string {
  const parts = [r.interval > 1 ? labels.every.replace('{n}', String(r.interval)).replace('{unit}', units[r.freq]) : labels[r.freq]]
  if (r.freq === 'weekly' && r.weekdays?.length) {
    const fmt = new Intl.DateTimeFormat(locale, { weekday: 'short' })
    // 2024-01-01 was a Monday
    const names = WEEKDAYS.filter((w) => r.weekdays!.includes(w)).map((w) => fmt.format(new Date(2024, 0, 1 + WEEKDAYS.indexOf(w))))
    parts.push(labels.on.replace('{days}', names.join(', ')))
  }
  if (r.until) parts.push(labels.until.replace('{date}', new Intl.DateTimeFormat(locale, { dateStyle: 'medium' }).format(parseMoment(r.until))))
  else if (r.count) parts.push(labels.times.replace('{n}', String(r.count)))
  return parts.join(' ')
}

// -----------------------------------------------------------------------------
// Planner view labels
// -----------------------------------------------------------------------------
export interface PlannerLabels {
  today: string
  month: string
  week: string
  day: string
  agenda: string
  previous: string
  next: string
  more: string
  allDay: string
  empty: string
  todos: string
  recurring: string
  readonly: string
  done: string
}

export const PLANNER_LABELS_EN: PlannerLabels = {
  today: 'Today',
  month: 'Month',
  week: 'Week',
  day: 'Day',
  agenda: 'Agenda',
  previous: 'Previous',
  next: 'Next',
  more: '+{n}',
  allDay: 'All day',
  empty: 'Nothing planned',
  todos: 'Tasks',
  recurring: 'Recurring',
  readonly: 'Read-only',
  done: 'done',
}

/** Labels of RecurrencePicker (UI texts plus summary templates). */
export interface RecurrencePickerLabels extends RecurrenceLabels {
  repeat: string
  none: string
  interval: string
  weekdays: string
  ends: string
  never: string
  onDate: string
  after: string
  occurrences: string
  units: Record<PlannerRecurrence['freq'], string>
}
