import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { extractCode, useSmartHomeStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })
const device = (id: string, room: string | null, on = false) => ({
  id,
  vendor: id.split(':')[0],
  name: id,
  room,
  kind: 'light',
  online: true,
  capabilities: ['on', 'off'],
  state: { on },
})
const snapshot = {
  connectors: [{ vendor: 'hue', state: 'connected', devices: 2 }],
  devices: [device('hue:a', 'Wohnzimmer', true), device('smartthings:b', 'wohnzimmer'), device('hue:c', null)],
  rooms: [
    { id: 'hue:r1', vendor: 'hue', name: 'Wohnzimmer', deviceIds: ['hue:a'], grouped: true },
    { id: 'smartthings:r2', vendor: 'smartthings', name: 'wohnzimmer', deviceIds: ['smartthings:b'], grouped: false },
    { id: 'hue:empty', vendor: 'hue', name: 'Leer', deviceIds: [], grouped: true },
  ],
  scenes: [],
  activity: [],
}

describe('smart home store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('merges rooms of several vendors by name and hides empty rooms', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json(snapshot))))
    const store = useSmartHomeStore()
    await store.load()
    expect(store.roomGroups).toHaveLength(1)
    expect(store.roomGroups[0]?.rooms.map((r) => r.id)).toEqual(['hue:r1', 'smartthings:r2'])
    expect(store.roomGroups[0]?.devices.map((d) => d.id)).toEqual(['hue:a', 'smartthings:b'])
  })

  it('sends a room command to every vendor room of the group', async () => {
    const calls: string[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, init?: RequestInit) => {
        calls.push(`${init?.method ?? 'GET'} ${url} ${init?.body ?? ''}`)
        return Promise.resolve(init?.method === 'POST' ? new Response(null, { status: 204 }) : json(snapshot))
      }),
    )
    const store = useSmartHomeStore()
    await store.load()
    await store.roomCommand(store.roomGroups[0]!, { type: 'off' })
    expect(calls).toContain('POST /api/v1/smarthome/rooms/hue%3Ar1/command {"type":"off"}')
    expect(calls).toContain('POST /api/v1/smarthome/rooms/smartthings%3Ar2/command {"type":"off"}')
  })

  it('updates the device from the command response and keeps errors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, init?: RequestInit) => {
        if (url.includes('/command') && init?.body?.toString().includes('unlock')) {
          return Promise.resolve(json({ error: { code: 'FORBIDDEN', message: 'Forbidden' } }, 403))
        }
        if (url.includes('/command')) return Promise.resolve(json({ ...device('hue:c', null), state: { on: true } }))
        return Promise.resolve(json(snapshot))
      }),
    )
    const store = useSmartHomeStore()
    await store.load()
    expect(await store.command('hue:c', { type: 'on' })).toBe(true)
    expect(store.byId.get('hue:c')?.state.on).toBe(true)
    expect(await store.command('hue:c', { type: 'unlock' })).toBe(false)
    expect(store.error).toBe('Forbidden')
  })

  it('builds the redirect URI from the page origin', async () => {
    const bodies: string[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn((_url: string, init?: RequestInit) => {
        bodies.push(String(init?.body))
        return Promise.resolve(json({ authorizeUrl: 'https://vendor.test/auth', state: 's'.repeat(30) }))
      }),
    )
    const store = useSmartHomeStore()
    await store.startOAuth('google')
    expect(bodies[0]).toBe(JSON.stringify({ redirectUri: `${window.location.origin}/api/v1/smarthome/oauth/callback` }))
    await store.startOAuth('google', 'https://www.google.com')
    expect(bodies[1]).toBe(JSON.stringify({ redirectUri: 'https://www.google.com' }))
  })

  it('extracts the code from a pasted redirect address', () => {
    expect(extractCode('https://www.google.com/?code=4/0Ab-cd&scope=x')).toBe('4/0Ab-cd')
    expect(extractCode('  4/0Ab-cd ')).toBe('4/0Ab-cd')
    expect(extractCode('https://www.google.com/?error=access_denied')).toBe('')
  })
})

describe('error handling', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('keeps the message of a failed action while polling continues', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) =>
        Promise.resolve(
          url.endsWith('/pair')
            ? json({ error: { code: 'HOST_NOT_LOCAL', message: 'The Hue bridge must be in the local network' } }, 400)
            : json(snapshot),
        ),
      ),
    )
    const store = useSmartHomeStore()
    expect(await store.pair('8.8.8.8')).toBe(false)
    await store.load()
    expect(store.error).toContain('local network')
  })
})
