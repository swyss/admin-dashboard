import type {
  BridgeCandidate,
  OAuthStartResult,
  SmartCommand,
  SmartDevice,
  SmartHomeState,
  SmartRoom,
  SmartRoomCommand,
} from '@app/api'
import { api, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export type OAuthVendor = 'smartthings' | 'google'
export const CALLBACK_PATH = '/api/v1/smarthome/oauth/callback'

/** Rooms of several vendors with the same name are shown as one room */
export interface RoomGroup {
  key: string
  name: string
  rooms: SmartRoom[]
  devices: SmartDevice[]
}

export const useSmartHomeStore = defineStore('smarthome', () => {
  const state = ref<SmartHomeState | null>(null)
  const error = ref<string | null>(null)
  const busy = ref<string | null>(null)
  const candidates = ref<BridgeCandidate[]>([])

  const devices = computed(() => state.value?.devices ?? [])
  const byId = computed(() => new Map(devices.value.map((d) => [d.id, d])))
  const roomGroups = computed<RoomGroup[]>(() => {
    const groups = new Map<string, RoomGroup>()
    for (const room of state.value?.rooms ?? []) {
      const key = room.name.trim().toLowerCase()
      const group = groups.get(key) ?? { key, name: room.name, rooms: [], devices: [] }
      group.rooms.push(room)
      for (const id of room.deviceIds) {
        const device = byId.value.get(id)
        if (device && !group.devices.includes(device)) group.devices.push(device)
      }
      groups.set(key, group)
    }
    return [...groups.values()].filter((g) => g.devices.length > 0).sort((a, b) => a.name.localeCompare(b.name))
  })

  function fail(err: unknown): void {
    error.value = errorMessage(err)
  }

  async function guarded<T>(key: string, task: () => Promise<T>): Promise<T | null> {
    busy.value = key
    try {
      const result = await task()
      error.value = null
      return result
    } catch (err) {
      fail(err)
      return null
    } finally {
      busy.value = null
    }
  }

  // Polling clears only its own errors, never the message of a failed action
  let loadFailed = false
  async function load(): Promise<void> {
    try {
      state.value = await api<SmartHomeState>('/smarthome')
      if (loadFailed) error.value = null
      loadFailed = false
    } catch (err) {
      fail(err)
      loadFailed = true
    }
  }

  function replaceDevice(device: SmartDevice): void {
    if (!state.value) return
    state.value = { ...state.value, devices: state.value.devices.map((d) => (d.id === device.id ? device : d)) }
  }

  async function command(deviceId: string, body: SmartCommand): Promise<boolean> {
    const device = await guarded(deviceId, () =>
      api<SmartDevice>(`/smarthome/devices/${encodeURIComponent(deviceId)}/command`, { method: 'POST', body }),
    )
    if (device) replaceDevice(device)
    return device !== null
  }

  /** Room command for every vendor room of the group */
  async function roomCommand(group: RoomGroup, body: SmartRoomCommand): Promise<void> {
    await guarded(`room:${group.key}`, async () => {
      await Promise.all(
        group.rooms.map((room) =>
          api(`/smarthome/rooms/${encodeURIComponent(room.id)}/command`, { method: 'POST', body }),
        ),
      )
    })
    await load()
  }

  async function activateScene(sceneId: string): Promise<void> {
    await guarded(`scene:${sceneId}`, () =>
      api(`/smarthome/scenes/${encodeURIComponent(sceneId)}/activate`, { method: 'POST' }),
    )
    await load()
  }

  async function refresh(): Promise<void> {
    const next = await guarded('refresh', () => api<SmartHomeState>('/smarthome/refresh', { method: 'POST' }))
    if (next) state.value = next
  }

  async function discover(): Promise<void> {
    const found = await guarded('discover', () => api<BridgeCandidate[]>('/smarthome/hue/discover'))
    if (found) candidates.value = found
  }

  async function pair(host: string): Promise<boolean> {
    const ok = await guarded('pair', () => api('/smarthome/hue/pair', { method: 'POST', body: { host } }))
    if (ok !== null) await load()
    return ok !== null
  }

  /** Automatic flow: the browser goes to the vendor and comes back to the callback */
  async function startOAuth(vendor: OAuthVendor, manualRedirect?: string): Promise<OAuthStartResult | null> {
    const manual = manualRedirect !== undefined
    const redirectUri = manual ? manualRedirect : `${window.location.origin}${CALLBACK_PATH}`
    return guarded(`oauth:${vendor}`, () =>
      api<OAuthStartResult>(`/smarthome/oauth/${vendor}/start${manual ? '?manual=true' : ''}`, {
        method: 'POST',
        body: { redirectUri },
      }),
    )
  }

  async function submitCode(stateToken: string, code: string): Promise<boolean> {
    const next = await guarded('code', () =>
      api<SmartHomeState>('/smarthome/oauth/code', { method: 'POST', body: { state: stateToken, code } }),
    )
    if (next) state.value = next
    return next !== null
  }

  async function disconnect(vendor: 'hue' | 'smartthings' | 'google'): Promise<void> {
    const next = await guarded(`disconnect:${vendor}`, () =>
      api<SmartHomeState>(`/smarthome/connections/${vendor}`, { method: 'DELETE' }),
    )
    if (next) state.value = next
  }

  return {
    state,
    error,
    busy,
    candidates,
    devices,
    byId,
    roomGroups,
    load,
    command,
    roomCommand,
    activateScene,
    refresh,
    discover,
    pair,
    startOAuth,
    submitCode,
    disconnect,
  }
})

/** Extracts `code` from a pasted redirect address (or returns the input if it is the code itself) */
export function extractCode(input: string): string {
  const text = input.trim()
  try {
    const url = new URL(text)
    return url.searchParams.get('code') ?? ''
  } catch {
    return text
  }
}
