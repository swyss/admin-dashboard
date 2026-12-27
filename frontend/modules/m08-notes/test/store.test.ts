import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useNotesStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })
const note = (content: string, sha: string) => ({
  path: 'a.md', folder: '', title: 'A', tags: [], pinned: false, created: null, updated: null, size: 1, excerpt: '', content, sha,
})

describe('notes store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('tracks unsaved changes', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json(note('x', 'a'.repeat(40))))))
    const store = useNotesStore()
    await store.open('a.md')
    expect(store.dirty).toBe(false)
    store.draft!.content = 'y'
    expect(store.dirty).toBe(true)
  })

  it('loads the server version on a conflict and saves on top of it', async () => {
    const bodies: unknown[] = []
    let saves = 0
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, init?: RequestInit) => {
        if (init?.method === 'PUT') {
          bodies.push(JSON.parse(String(init.body)))
          saves++
          return Promise.resolve(saves === 1 ? json({ error: { code: 'NOTE_CONFLICT', message: 'changed' } }, 409) : json(note('mine', 'c'.repeat(40))))
        }
        if (String(url).startsWith('/api/v1/notes/file')) return Promise.resolve(json(note(saves ? 'theirs' : 'base', saves ? 'b'.repeat(40) : 'a'.repeat(40))))
        return Promise.resolve(json(String(url).includes('/tags') ? {} : []))
      }),
    )
    const store = useNotesStore()
    await store.open('a.md')
    store.draft!.content = 'mine'
    expect(await store.save()).toBe(false)
    expect(store.conflict?.content).toBe('theirs')
    expect(await store.save(true)).toBe(true)
    expect((bodies[1] as { baseSha: string }).baseSha).toBe('b'.repeat(40))
    expect(store.conflict).toBeNull()
    expect(store.current?.content).toBe('mine')
  })
})
