import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useLedgerStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

describe('ledger store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('loads month and year, and reloads the year after a change', async () => {
    const calls: string[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, init?: RequestInit) => {
        calls.push(`${init?.method ?? 'GET'} ${url}`)
        if (url.includes('/year')) return Promise.resolve(json({ year: 2026, months: [], byCategory: [], categories: [], currency: 'CHF' }))
        if (init?.method === 'POST') return Promise.resolve(json({ id: 'a1' }, 201))
        return Promise.resolve(json({ month: '2026-12', entries: [], expenses: 0, income: 0, balance: 0, byCategory: [], byDay: {}, currency: 'CHF' }))
      }),
    )
    const store = useLedgerStore()
    store.month = '2026-12'
    await store.load()
    await store.load()
    expect(calls.filter((c) => c.includes('/year'))).toHaveLength(1) // year cached
    await store.add({ date: '2026-12-01', description: 'x', category: 'y', amount: 1, kind: 'expense', account: '' })
    expect(calls.filter((c) => c.includes('/year'))).toHaveLength(2)
    expect(calls).toContain('POST /api/v1/ledger/entries')
  })
})
