import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useRelationshipStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

describe('relationship store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('reloads the overview after a mutation', async () => {
    const calls: string[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, init?: RequestInit) => {
        calls.push(`${init?.method ?? 'GET'} ${url}`)
        return Promise.resolve(json(url.endsWith('/relationship') ? { profile: null, notes: [] } : {}))
      }),
    )
    const store = useRelationshipStore()
    expect(await store.checkIn('a', 4)).toBe(true)
    expect(calls).toEqual(['PUT /api/v1/relationship/moods', 'GET /api/v1/relationship'])
    expect(store.data?.profile).toBeNull()
  })

  it('keeps the error of a failed mutation', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json({ error: { code: 'FORBIDDEN', message: 'Insufficient permissions' } }, 403))))
    const store = useRelationshipStore()
    expect(await store.addNote({ text: 'x', color: 'yellow' })).toBe(false)
    expect(store.error).toBe('Insufficient permissions')
    expect(store.saving).toBe(false)
  })
})
