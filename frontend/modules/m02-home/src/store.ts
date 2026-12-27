import type {
  Calendar,
  CalendarEvent,
  HomeStatus,
  Plant,
  PlantCreate,
  PlantUpdate,
  TodoItem,
  TodoListInfo,
  Weather,
} from '@app/api'
import { api, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { computed, reactive, ref } from 'vue'

type Section = 'status' | 'weather' | 'calendar' | 'todo' | 'plants'

const enc = encodeURIComponent

export const useHomeStore = defineStore('home', () => {
  const status = ref<HomeStatus | null>(null)
  const weather = ref<Weather | null>(null)
  const calendars = ref<Calendar[]>([])
  const hiddenCalendars = ref<string[]>([])
  const events = ref<CalendarEvent[]>([])
  const lists = ref<TodoListInfo[]>([])
  const items = ref<Record<string, TodoItem[]>>({})
  const plants = ref<Plant[]>([])
  const pending = ref<string[]>([])

  // Sections load independently: one failing upstream must not blank the page
  const loading = reactive<Record<Section, boolean>>({ status: false, weather: false, calendar: false, todo: false, plants: false })
  const errors = reactive<Record<Section, string | null>>({ status: null, weather: null, calendar: null, todo: null, plants: null })

  async function run<T>(section: Section, task: () => Promise<T>): Promise<T | undefined> {
    loading[section] = true
    try {
      const result = await task()
      errors[section] = null
      return result
    } catch (err) {
      errors[section] = errorMessage(err)
      return undefined
    } finally {
      loading[section] = false
    }
  }

  async function withPending<T>(key: string, task: () => Promise<T>): Promise<T | undefined> {
    if (pending.value.includes(key)) return undefined
    pending.value = [...pending.value, key]
    try {
      return await task()
    } finally {
      pending.value = pending.value.filter((k) => k !== key)
    }
  }

  // ---------------------------------------------------------------------------
  // Loading
  // ---------------------------------------------------------------------------
  const loadStatus = () => run('status', async () => (status.value = await api<HomeStatus>('/home/status')))
  const loadWeather = () => run('weather', async () => (weather.value = await api<Weather>('/home/weather')))
  const loadCalendars = () => run('calendar', async () => (calendars.value = await api<Calendar[]>('/home/calendars')))

  let lastRange: { start: Date; end: Date } | null = null
  let rangeRequest = 0
  async function loadEvents(start: Date, end: Date): Promise<void> {
    lastRange = { start, end }
    const id = ++rangeRequest
    const query = `start=${enc(start.toISOString())}&end=${enc(end.toISOString())}`
    const result = await run('calendar', () => api<CalendarEvent[]>(`/home/events?${query}`))
    if (result && id === rangeRequest) events.value = result // ignore stale responses
  }

  async function loadTodo(): Promise<void> {
    const result = await run('todo', async () => {
      const l = await api<TodoListInfo[]>('/home/todo')
      const entries = await Promise.all(l.map(async (x) => [x.id, await api<TodoItem[]>(`/home/todo/${enc(x.id)}/items`)] as const))
      return { l, entries }
    })
    if (!result) return
    lists.value = result.l
    items.value = Object.fromEntries(result.entries)
  }

  const loadPlants = () => run('plants', async () => (plants.value = await api<Plant[]>('/home/plants')))

  async function loadAll(): Promise<void> {
    await Promise.all([
      loadStatus(),
      loadWeather(),
      loadCalendars(),
      loadTodo(),
      loadPlants(),
      lastRange ? loadEvents(lastRange.start, lastRange.end) : Promise.resolve(),
    ])
  }

  // ---------------------------------------------------------------------------
  // Calendar filter
  // ---------------------------------------------------------------------------
  const calendarColor = computed(() => Object.fromEntries(calendars.value.map((c) => [c.id, c.color])))
  const visibleEvents = computed(() =>
    events.value
      .filter((e) => !hiddenCalendars.value.includes(e.calendarId))
      .map((e) => ({ ...e, color: calendarColor.value[e.calendarId] })),
  )
  function toggleCalendar(id: string): void {
    hiddenCalendars.value = hiddenCalendars.value.includes(id)
      ? hiddenCalendars.value.filter((c) => c !== id)
      : [...hiddenCalendars.value, id]
  }

  // ---------------------------------------------------------------------------
  // Todo mutations (optimistic update with rollback on error)
  // ---------------------------------------------------------------------------
  function setItems(listId: string, next: TodoItem[]): void {
    items.value = { ...items.value, [listId]: next }
    lists.value = lists.value.map((l) =>
      l.id === listId ? { ...l, openCount: next.filter((i) => i.status === 'needs_action').length } : l,
    )
  }

  async function addTodo(listId: string, summary: string, due: string | null): Promise<void> {
    await withPending(`add:${listId}`, async () => {
      const created = await api<TodoItem>(`/home/todo/${enc(listId)}/items`, { method: 'POST', body: { summary, due } })
      setItems(listId, [...(items.value[listId] ?? []), created])
    })
  }

  async function toggleTodo(item: TodoItem): Promise<void> {
    const before = items.value[item.listId] ?? []
    const status = item.status === 'completed' ? 'needs_action' : 'completed'
    setItems(item.listId, before.map((i) => (i.id === item.id ? { ...i, status } : i)))
    try {
      await withPending(item.id, () =>
        api<TodoItem>(`/home/todo/${enc(item.listId)}/items/${enc(item.id)}`, { method: 'PATCH', body: { status } }),
      )
    } catch (err) {
      setItems(item.listId, before)
      throw err
    }
  }

  async function removeTodo(item: TodoItem): Promise<void> {
    const before = items.value[item.listId] ?? []
    setItems(item.listId, before.filter((i) => i.id !== item.id))
    try {
      await api(`/home/todo/${enc(item.listId)}/items/${enc(item.id)}`, { method: 'DELETE' })
    } catch (err) {
      setItems(item.listId, before)
      throw err
    }
  }

  // ---------------------------------------------------------------------------
  // Plants
  // ---------------------------------------------------------------------------
  function replacePlant(plant: Plant): void {
    const exists = plants.value.some((p) => p.id === plant.id)
    plants.value = exists ? plants.value.map((p) => (p.id === plant.id ? plant : p)) : [...plants.value, plant]
  }

  const care = (plant: Plant, action: 'water' | 'fertilize') =>
    withPending(`plant:${plant.id}`, async () =>
      replacePlant(await api<Plant>(`/home/plants/${plant.id}/${action}`, { method: 'POST' })),
    )

  async function savePlant(data: PlantCreate | PlantUpdate, id?: number): Promise<void> {
    const saved = id
      ? await api<Plant>(`/home/plants/${id}`, { method: 'PUT', body: data })
      : await api<Plant>('/home/plants', { method: 'POST', body: data })
    replacePlant(saved)
  }

  async function deletePlant(id: number): Promise<void> {
    await api(`/home/plants/${id}`, { method: 'DELETE' })
    plants.value = plants.value.filter((p) => p.id !== id)
  }

  const plantSummary = computed(() => ({
    thirsty: plants.value.filter((p) => p.health === 'thirsty').length,
    due: plants.value.filter((p) => (p.daysUntilWatering ?? 1) <= 0).length,
  }))

  return {
    status,
    weather,
    calendars,
    hiddenCalendars,
    events,
    visibleEvents,
    lists,
    items,
    plants,
    pending,
    loading,
    errors,
    plantSummary,
    loadAll,
    loadStatus,
    loadWeather,
    loadEvents,
    loadCalendarsOnce: () => (calendars.value.length ? Promise.resolve() : loadCalendars()),
    loadTodo,
    loadPlants,
    toggleCalendar,
    addTodo,
    toggleTodo,
    removeTodo,
    water: (p: Plant) => care(p, 'water'),
    fertilize: (p: Plant) => care(p, 'fertilize'),
    savePlant,
    deletePlant,
  }
})
