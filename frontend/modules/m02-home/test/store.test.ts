import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useHomeStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })
const item = (id: string, status = 'needs_action') => ({ id, listId: 'todo.a', summary: id, status })

describe('home store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('isolates section errors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) =>
        Promise.resolve(
          url.endsWith('/home/weather')
            ? json({ error: { code: 'UPSTREAM_ERROR', message: 'Home Assistant not reachable' } }, 502)
            : json([]),
        ),
      ),
    )
    const store = useHomeStore()
    await Promise.all([store.loadWeather(), store.loadPlants()])
    expect(store.errors.weather).toBe('Home Assistant not reachable')
    expect(store.errors.plants).toBeNull()
  })

  it('loads todo lists with their items', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) =>
        Promise.resolve(url.endsWith('/home/todo') ? json([{ id: 'todo.a', name: 'A', openCount: 1 }]) : json([item('x')])),
      ),
    )
    const store = useHomeStore()
    await store.loadTodo()
    expect(store.items['todo.a']).toHaveLength(1)
  })

  it('toggles optimistically and rolls back on error', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json({ error: { code: 'FORBIDDEN', message: 'no' } }, 403))))
    const store = useHomeStore()
    store.lists = [{ id: 'todo.a', name: 'A', openCount: 1 }]
    store.items = { 'todo.a': [item('x')] as never }
    await expect(store.toggleTodo(store.items['todo.a']![0]!)).rejects.toThrow('no')
    expect(store.items['todo.a']![0]!.status).toBe('needs_action')
    expect(store.lists[0]!.openCount).toBe(1)
  })

  it('updates open count after completing an item', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json(item('x', 'completed')))))
    const store = useHomeStore()
    store.lists = [{ id: 'todo.a', name: 'A', openCount: 1 }]
    store.items = { 'todo.a': [item('x')] as never }
    await store.toggleTodo(store.items['todo.a']![0]!)
    expect(store.lists[0]!.openCount).toBe(0)
  })

  it('filters hidden calendars and applies calendar colours', () => {
    const store = useHomeStore()
    store.calendars = [
      { id: 'calendar.a', name: 'A', color: '#111' },
      { id: 'calendar.b', name: 'B', color: '#222' },
    ]
    store.events = [
      { id: '1', calendarId: 'calendar.a', title: 'x', start: '2026-12-01T10:00:00Z', end: '2026-12-01T11:00:00Z', allDay: false },
      { id: '2', calendarId: 'calendar.b', title: 'y', start: '2026-12-01T10:00:00Z', end: '2026-12-01T11:00:00Z', allDay: false },
    ]
    store.toggleCalendar('calendar.b')
    expect(store.visibleEvents.map((e) => [e.id, e.color])).toEqual([['1', '#111']])
  })

  it('ignores stale event responses', async () => {
    let resolveFirst: (r: Response) => void = () => {}
    const fetchMock = vi
      .fn()
      .mockImplementationOnce(() => new Promise<Response>((r) => (resolveFirst = r)))
      .mockImplementationOnce(() => Promise.resolve(json([{ id: 'new' }])))
    vi.stubGlobal('fetch', fetchMock)
    const store = useHomeStore()
    const first = store.loadEvents(new Date(2026, 0, 1), new Date(2026, 1, 1))
    await store.loadEvents(new Date(2026, 1, 1), new Date(2026, 2, 1))
    resolveFirst(json([{ id: 'old' }]))
    await first
    expect(store.events.map((e) => e.id)).toEqual(['new'])
  })
})
