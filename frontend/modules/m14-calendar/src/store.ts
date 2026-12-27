import type { CalendarAgenda, CalendarEventData, CalendarEventInput, CalendarOccurrence, CalendarTodoItem, TaskList } from '@app/api'
import { dayKey, type PlannerEvent, type PlannerEventPayload, type PlannerTodo, type TodoQuickAddValue } from '@app/components'
import { api, errorMessage, safeStorage } from '@app/core'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

const enc = encodeURIComponent
const HIDDEN_KEY = 'calendar.hiddenSources'
const SOURCE_COLORS: Record<string, string> = { calendar: 'primary', tasks: 'warning', home: 'secondary' }

function readHidden(): string[] {
  try {
    const value: unknown = JSON.parse(safeStorage.get(HIDDEN_KEY) ?? '[]')
    return Array.isArray(value) ? value.filter((v): v is string => typeof v === 'string') : []
  } catch {
    return []
  }
}

export const toPlannerEvent = (o: CalendarOccurrence): PlannerEvent => ({
  id: o.id,
  title: o.title,
  start: o.start,
  end: o.end,
  allDay: o.allDay,
  color: o.color ?? SOURCE_COLORS[o.source] ?? 'primary',
  location: o.location || null,
  description: o.description || null,
  source: o.source,
  recurring: o.recurring,
  readonly: o.readonly,
})

export const toPlannerTodo = (t: CalendarTodoItem): PlannerTodo => ({
  id: t.id,
  text: t.text,
  done: t.done,
  due: t.due,
  priority: t.priority ?? null,
  listTitle: t.listTitle,
  tags: t.tags,
})

export const useCalendarStore = defineStore('calendar', () => {
  const agenda = ref<CalendarAgenda | null>(null)
  const range = ref<{ start: Date; end: Date } | null>(null)
  const lists = ref<{ value: string; title: string }[]>([])
  const hidden = ref<string[]>(readHidden())
  const pendingTodos = ref<string[]>([])
  const loading = ref(false)
  const busy = ref(false)
  const error = ref<string | null>(null)
  let sequence = 0

  const sources = computed(() => agenda.value?.sources ?? [])
  const unavailable = computed(() => sources.value.filter((s) => !s.available && !hidden.value.includes(s.id)))
  const occurrences = computed(() => (agenda.value?.events ?? []).filter((e) => !hidden.value.includes(e.source)))
  const events = computed(() => occurrences.value.map(toPlannerEvent))
  const todos = computed(() => (hidden.value.includes('tasks') ? [] : (agenda.value?.todos ?? []).map(toPlannerTodo)))
  const eventDays = computed(() => [...new Set(occurrences.value.map((e) => e.start.slice(0, 10)))])
  const todoDays = computed(() => [...new Set(todos.value.filter((t) => !t.done).map((t) => t.due))])

  const fail = (err: unknown) => (error.value = errorMessage(err))

  function occurrence(id: string): CalendarOccurrence | undefined {
    return agenda.value?.events.find((e) => e.id === id)
  }
  function todo(id: string): CalendarTodoItem | undefined {
    return agenda.value?.todos.find((t) => t.id === id)
  }

  /** Loads `[start, end)`; responses of superseded requests are dropped. */
  async function load(start?: Date, end?: Date): Promise<void> {
    if (start && end) range.value = { start, end }
    if (!range.value) return
    const current = ++sequence
    loading.value = true
    try {
      const query = `start=${dayKey(range.value.start)}&end=${dayKey(range.value.end)}&home=${!hidden.value.includes('home')}`
      const result = await api<CalendarAgenda>(`/calendar?${query}`, { timeoutMs: 20_000 })
      if (current !== sequence) return
      agenda.value = result
      error.value = null
    } catch (err) {
      if (current === sequence) fail(err)
    } finally {
      if (current === sequence) loading.value = false
    }
  }

  async function loadLists(): Promise<void> {
    try {
      const result = await api<TaskList[]>('/tasks')
      lists.value = result.map((l) => ({ value: l.slug, title: l.title }))
    } catch {
      lists.value = []
    }
  }

  function toggleSource(id: string, visible: boolean): void {
    const wasHome = hidden.value.includes('home')
    hidden.value = visible ? hidden.value.filter((s) => s !== id) : [...new Set([...hidden.value, id])]
    safeStorage.set(HIDDEN_KEY, JSON.stringify(hidden.value))
    // Home events are only fetched while shown
    if (id === 'home' && wasHome && visible) void load()
  }

  async function mutate(task: () => Promise<unknown>): Promise<boolean> {
    busy.value = true
    try {
      await task()
      error.value = null
      await load()
      return true
    } catch (err) {
      fail(err)
      return false
    } finally {
      busy.value = false
    }
  }

  const getEvent = (id: string) => api<CalendarEventData>(`/calendar/events/${enc(id)}`)

  const createEvent = (payload: PlannerEventPayload) =>
    mutate(() => api<CalendarEventData>('/calendar/events', { method: 'POST', body: { ...payload, exdates: [] } satisfies CalendarEventInput }))

  /** Updates the whole appointment (series); keeps exceptions that are still within the series. */
  const updateEvent = (id: string, payload: PlannerEventPayload, exdates: string[] = []) =>
    mutate(() =>
      api<CalendarEventData>(`/calendar/events/${enc(id)}`, {
        method: 'PUT',
        body: { ...payload, exdates: payload.repeat ? exdates.filter((d) => d >= payload.start.slice(0, 10)) : [] } satisfies CalendarEventInput,
      }),
    )

  /** Deletes the appointment, or only one day of a series when `occurrence` (YYYY-MM-DD) is given. */
  const deleteEvent = (id: string, occurrence?: string) =>
    mutate(() => api(`/calendar/events/${enc(id)}${occurrence ? `?occurrence=${enc(occurrence)}` : ''}`, { method: 'DELETE' }))

  async function toggleTodo(id: string, done: boolean): Promise<boolean> {
    const item = todo(id)
    if (!item || pendingTodos.value.includes(id)) return false
    pendingTodos.value = [...pendingTodos.value, id]
    item.done = done // optimistic
    try {
      await api(`/tasks/${enc(item.listSlug)}/items/${enc(item.itemId)}`, { method: 'PATCH', body: { done } })
      error.value = null
      return true
    } catch (err) {
      item.done = !done
      fail(err)
      return false
    } finally {
      pendingTodos.value = pendingTodos.value.filter((p) => p !== id)
    }
  }

  const addTodo = (value: TodoQuickAddValue) =>
    mutate(() => api(`/tasks/${enc(value.list)}/items`, { method: 'POST', body: { text: value.text, due: value.due, tags: [] } }))

  return {
    agenda,
    range,
    lists,
    hidden,
    pendingTodos,
    loading,
    busy,
    error,
    sources,
    unavailable,
    events,
    todos,
    eventDays,
    todoDays,
    occurrence,
    load,
    loadLists,
    toggleSource,
    getEvent,
    createEvent,
    updateEvent,
    deleteEvent,
    toggleTodo,
    addTodo,
  }
})
