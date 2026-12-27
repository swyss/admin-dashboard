import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useRepoStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })
const status = (key: string, state = 'synced') => ({ key, title: key, remote: '', branch: 'main', head: 'abc', ahead: 0, behind: 0, state, lastSyncAt: null, lastError: null, files: 1 })

describe('repo store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('loads statuses keyed by repository', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json([status('notes'), status('tasks', 'local')]))))
    const store = useRepoStore()
    await store.load()
    expect(store.statuses.tasks?.state).toBe('local')
  })

  it('keeps the error of a failed sync and reloads', async () => {
    const fetchMock = vi.fn((url: string) =>
      Promise.resolve(url.endsWith('/sync') ? json({ error: { code: 'SYNC_CONFLICT', message: 'conflict' } }, 409) : json([status('notes', 'conflict')])),
    )
    vi.stubGlobal('fetch', fetchMock)
    const store = useRepoStore()
    expect(await store.sync('notes')).toBe(false)
    expect(store.error).toBe('conflict')
    expect(store.statuses.notes?.state).toBe('conflict')
    expect(store.busy).toBeNull()
  })
})
