import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useTasksStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })
const list = (slug: string, items: unknown[] = []) => ({ slug, title: slug, description: '', items, open: items.length, done: 0 })

describe('tasks store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('selects the first list and replaces changed lists', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, init?: RequestInit) =>
        Promise.resolve(init?.method === 'POST' ? json(list('a', [{ id: 'x1', text: 'Neu', done: false, tags: [] }])) : json([list('a'), list('b')])),
      ),
    )
    const store = useTasksStore()
    await store.load()
    expect(store.selected).toBe('a')
    await store.add('a', { text: 'Neu', tags: [] })
    expect(store.current?.items).toHaveLength(1)
    expect(store.lists).toHaveLength(2)
  })

  it('collects due tasks across lists', () => {
    const store = useTasksStore()
    store.lists = [
      list('a', [
        { id: '1', text: 'bald', done: false, due: '2026-12-22', tags: [] },
        { id: '2', text: 'später', done: false, due: '2027-02-01', tags: [] },
        { id: '3', text: 'erledigt', done: true, due: '2026-12-21', tags: [] },
      ]),
      list('b', [{ id: '4', text: 'überfällig', done: false, due: '2026-12-01', tags: [] }]),
    ] as never
    expect(store.dueWithin(7, new Date(2026, 11, 20)).map((d) => d.text)).toEqual(['überfällig', 'bald'])
  })
})
