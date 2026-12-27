import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { TREND_POINTS, useProcessStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

function snapshot(temperature: number) {
  return {
    enabled: true,
    timeFactor: 10,
    batch: { id: 'B-0001', state: 'running', phases: [], produced: 0 },
    loops: [{ tag: 'TIC-101', label: 'T', pv: temperature, sp: 65, out: 10, mode: 'auto', unit: '°C', min: 0, max: 100 }],
    equipment: { reactor: { temperature, level: 40 }, feedFlow: { value: 1, total: 2 } },
  }
}

describe('process store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('collects a bounded trend from the polled snapshots', async () => {
    let temperature = 20
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json(snapshot(temperature++)))))
    const store = useProcessStore()
    for (let i = 0; i < TREND_POINTS + 5; i++) await store.load()
    expect(store.trend).toHaveLength(TREND_POINTS)
    expect(store.trend.at(-1)?.temperature).toBe(20 + TREND_POINTS + 4)
  })

  it('sends commands and loop changes, and keeps the error of a rejected command', async () => {
    const calls: string[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, init?: RequestInit) => {
        calls.push(`${init?.method ?? 'GET'} ${url} ${init?.body ?? ''}`)
        if (url.endsWith('/command')) return Promise.resolve(json({ error: { code: 'INTERLOCK', message: 'Start interlocks are not released' } }, 409))
        if (url.includes('/loops/')) return Promise.resolve(json({ ...snapshot(50).loops[0], sp: 70 }))
        return Promise.resolve(json(snapshot(50)))
      }),
    )
    const store = useProcessStore()
    await store.load()
    expect(await store.command('start')).toBe(false)
    expect(store.error).toContain('interlocks')
    await store.updateLoop('TIC-101', { sp: 70 })
    expect(store.state?.loops[0]?.sp).toBe(70)
    expect(calls).toContain('PUT /api/v1/process/loops/TIC-101 {"sp":70}')
  })
})
