import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { toPlannerEvent, useCalendarStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })
const agenda = {
  timezone: 'Europe/Zurich',
  start: '2027-01-01',
  end: '2027-02-01',
  events: [
    {
      id: 'abcd1234@2027-01-05T18:00:00+01:00',
      eventId: 'abcd1234',
      source: 'calendar',
      title: 'Yoga',
      allDay: false,
      start: '2027-01-05T18:00:00+01:00',
      end: '2027-01-05T19:00:00+01:00',
      color: null,
      location: '',
      description: '',
      recurring: true,
      readonly: false,
    },
    { id: 'home:cal:1', eventId: '1', source: 'home', title: 'Feiertag', allDay: true, start: '2027-01-06', end: '2027-01-07', color: null, location: '', description: '', recurring: false, readonly: true },
  ],
  todos: [{ id: 'haushalt:t1', listSlug: 'haushalt', listTitle: 'Haushalt', itemId: 't1', text: 'Velo', done: false, due: '2027-01-05', priority: null, tags: [] }],
  sources: [
    { id: 'calendar', name: 'Termine', color: 'primary', readonly: false, available: true, message: null },
    { id: 'tasks', name: 'Aufgaben', color: 'warning', readonly: false, available: true, message: null },
    { id: 'home', name: 'Home', color: 'secondary', readonly: true, available: false, message: 'timeout' },
  ],
}

describe('calendar store', () => {
  beforeEach(() => {
    localStorage.clear()
    setActivePinia(createPinia())
  })
  afterEach(() => vi.unstubAllGlobals())

  it('loads a range, maps events and filters sources', async () => {
    const fetchMock = vi.fn((_url: string) => Promise.resolve(json(agenda)))
    vi.stubGlobal('fetch', fetchMock)
    const store = useCalendarStore()
    await store.load(new Date(2027, 0, 1), new Date(2027, 1, 1))
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/v1/calendar?start=2027-01-01&end=2027-02-01&home=true')
    expect(store.events.map((e) => [e.title, e.color])).toEqual([
      ['Yoga', 'primary'],
      ['Feiertag', 'secondary'],
    ])
    expect(store.unavailable.map((s) => s.id)).toEqual(['home'])
    expect(store.eventDays).toEqual(['2027-01-05', '2027-01-06'])

    store.toggleSource('home', false)
    expect(store.events).toHaveLength(1)
    expect(store.unavailable).toHaveLength(0)
    expect(JSON.parse(localStorage.getItem('calendar.hiddenSources')!)).toEqual(['home'])
    store.toggleSource('tasks', false)
    expect(store.todos).toHaveLength(0)
  })

  it('toggles todos optimistically and rolls back on errors', async () => {
    const calls: [string, RequestInit | undefined][] = []
    let fail = false
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, init?: RequestInit) => {
        calls.push([url, init])
        if (init?.method === 'PATCH') return Promise.resolve(fail ? json({ error: { code: 'X', message: 'kaputt' } }, 500) : json({}))
        return Promise.resolve(json(structuredClone(agenda)))
      }),
    )
    const store = useCalendarStore()
    await store.load(new Date(2027, 0, 1), new Date(2027, 1, 1))
    expect(await store.toggleTodo('haushalt:t1', true)).toBe(true)
    expect(calls.at(-1)![0]).toBe('/api/v1/tasks/haushalt/items/t1')
    expect(JSON.parse(String(calls.at(-1)![1]!.body))).toEqual({ done: true })
    expect(store.todos[0]!.done).toBe(true)
    fail = true
    expect(await store.toggleTodo('haushalt:t1', false)).toBe(false)
    expect(store.todos[0]!.done).toBe(true)
    expect(store.error).toBe('kaputt')
  })

  it('sends payloads for create, update and occurrence delete', async () => {
    const calls: [string, RequestInit | undefined][] = []
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, init?: RequestInit) => {
        calls.push([url, init])
        return Promise.resolve(init?.method === 'DELETE' ? new Response(null, { status: 204 }) : json(init?.method ? {} : agenda))
      }),
    )
    const store = useCalendarStore()
    await store.load(new Date(2027, 0, 1), new Date(2027, 1, 1))
    const payload = {
      title: 'Yoga',
      allDay: false,
      start: '2027-01-12T18:00:00+01:00',
      end: '2027-01-12T19:00:00+01:00',
      location: '',
      description: '',
      color: null,
      repeat: { freq: 'weekly' as const, interval: 1, until: null, count: null, weekdays: null },
    }
    await store.updateEvent('abcd1234', payload, ['2027-01-05', '2027-01-19'])
    const put = calls.find(([, i]) => i?.method === 'PUT')!
    expect(JSON.parse(String(put[1]!.body)).exdates).toEqual(['2027-01-19'])
    await store.deleteEvent('abcd1234', '2027-01-19')
    expect(calls.find(([, i]) => i?.method === 'DELETE')![0]).toBe('/api/v1/calendar/events/abcd1234?occurrence=2027-01-19')
    await store.addTodo({ text: 'Milch', due: '2027-01-05', list: 'haushalt' })
    expect(calls.find(([u, i]) => i?.method === 'POST' && u.includes('/tasks/'))![0]).toBe('/api/v1/tasks/haushalt/items')
  })

  it('maps occurrences without colour by source', () => {
    expect(toPlannerEvent({ ...agenda.events[0]!, source: 'tasks' } as never).color).toBe('warning')
  })
})
