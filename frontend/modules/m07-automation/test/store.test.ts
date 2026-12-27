import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useAutomationStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(status === 204 ? null : JSON.stringify(body), { status })
const device = (id: number, extra: Record<string, unknown> = {}) => ({ id, name: `d${id}`, kind: 'actuator', status: 'online', gatewayId: null, state: {}, config: {}, ...extra })

describe('automation store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('loads devices with summary and exposes gateways', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) =>
        Promise.resolve(url.endsWith('/summary') ? json({ total: 2 }) : json([device(1, { kind: 'gateway' }), device(2)])),
      ),
    )
    const store = useAutomationStore()
    await store.loadDevices()
    expect(store.summary?.total).toBe(2)
    expect(store.gateways.map((g) => g.id)).toEqual([1])
    expect(store.byId.get(2)?.name).toBe('d2')
  })

  it('replaces the device after a control command and reports errors', async () => {
    const fetchMock = vi.fn((url: string, init?: RequestInit) => {
      if (url.endsWith('/control')) {
        expect(JSON.parse(String(init?.body))).toEqual({ on: true })
        return Promise.resolve(json(device(2, { state: { on: true } })))
      }
      return Promise.resolve(json({ error: { code: 'DEVICE_UNAVAILABLE', message: 'Device is offline' } }, 409))
    })
    vi.stubGlobal('fetch', fetchMock)
    const store = useAutomationStore()
    store.devices = [device(2)] as never
    await store.control(2, { on: true })
    expect(store.devices[0]!.state.on).toBe(true)
    await store.action(2, 'restart')
    expect(store.error).toBe('Device is offline')
    expect(store.isBusy('action:2')).toBe(false)
  })

  it('encodes usernames in user requests', async () => {
    const fetchMock = vi.fn(() => Promise.resolve(json([])))
    vi.stubGlobal('fetch', fetchMock)
    const store = useAutomationStore()
    await store.updateUser('a.b', { role: 'viewer' })
    expect(String((fetchMock.mock.calls[0] as unknown[])[0])).toBe('/api/v1/users/a.b')
  })
})
