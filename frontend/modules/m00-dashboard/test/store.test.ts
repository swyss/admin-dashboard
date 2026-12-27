import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useDashboardStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

const alarm = {
  id: 'alm-1',
  deviceId: 'dev-001',
  severity: 'critical',
  message: 'Inverter fault',
  raisedAt: '2026-01-01T00:00:00.000Z',
  acknowledged: false,
  acknowledgedBy: null,
}

describe('dashboard store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('loads all dashboard data', async () => {
    const responses: Record<string, unknown> = {
      '/api/v1/dashboard/kpis': { devicesTotal: 1, devicesOnline: 1, activeAlarms: 1, energyTodayKwh: 1, availabilityPct: 100 },
      '/api/v1/devices': [],
      '/api/v1/alarms': [alarm],
      '/api/v1/activity': [],
    }
    vi.stubGlobal('fetch', vi.fn((url: string) => Promise.resolve(json(responses[url]))))
    const store = useDashboardStore()
    await store.load()
    expect(store.error).toBeNull()
    expect(store.activeAlarms).toHaveLength(1)
  })

  it('exposes load errors', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json({ error: { code: 'X', message: 'boom' } }, 500))))
    const store = useDashboardStore()
    await store.load()
    expect(store.error).toBe('boom')
  })

  it('acknowledges alarms and updates state', async () => {
    const fetchMock = vi.fn(() => Promise.resolve(json({ ...alarm, acknowledged: true, acknowledgedBy: 'admin' })))
    vi.stubGlobal('fetch', fetchMock)
    const store = useDashboardStore()
    store.alarms = [alarm as never]
    await store.acknowledge('alm-1')
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/alarms/alm-1/ack', expect.objectContaining({ method: 'POST' }))
    expect(store.activeAlarms).toHaveLength(0)
    expect(store.pendingAck.size).toBe(0)
  })
})
