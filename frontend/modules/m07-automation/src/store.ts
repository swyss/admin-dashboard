import type {
  AutomationDevice,
  ConfigField,
  DeviceAction,
  DeviceControl,
  DeviceCreate,
  DeviceEvent,
  DeviceSummary,
  DeviceUpdate,
  PairingSession,
  Permission,
  UserAccount,
  UserCreate,
  UserUpdate,
} from '@app/api'
import { api, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

const enc = encodeURIComponent

export const useAutomationStore = defineStore('automation', () => {
  const devices = ref<AutomationDevice[]>([])
  const summary = ref<DeviceSummary | null>(null)
  const schema = ref<Record<string, ConfigField[]>>({})
  const events = ref<DeviceEvent[]>([])
  const deviceEvents = ref<DeviceEvent[]>([])
  const pairings = ref<Record<number, PairingSession | null>>({})
  const permissions = ref<Permission[]>([])
  const users = ref<UserAccount[]>([])
  const error = ref<string | null>(null)
  const busy = ref<string[]>([])

  const gateways = computed(() => devices.value.filter((d) => d.kind === 'gateway'))
  const byId = computed(() => new Map(devices.value.map((d) => [d.id, d])))

  async function guarded<T>(key: string, task: () => Promise<T>): Promise<T | undefined> {
    busy.value = [...busy.value, key]
    try {
      const result = await task()
      error.value = null
      return result
    } catch (err) {
      error.value = errorMessage(err)
      return undefined
    } finally {
      busy.value = busy.value.filter((k) => k !== key)
    }
  }
  const isBusy = (key: string) => busy.value.includes(key)

  function replace(device: AutomationDevice): AutomationDevice {
    devices.value = devices.value.some((d) => d.id === device.id)
      ? devices.value.map((d) => (d.id === device.id ? device : d))
      : [...devices.value, device]
    return device
  }

  // -- Loading ------------------------------------------------------------------
  async function loadDevices(): Promise<void> {
    await guarded('devices', async () => {
      const [list, sum] = await Promise.all([api<AutomationDevice[]>('/automation/devices'), api<DeviceSummary>('/automation/summary')])
      devices.value = list
      summary.value = sum
    })
  }
  async function loadSchema(): Promise<void> {
    if (Object.keys(schema.value).length) return
    await guarded('schema', async () => (schema.value = await api<Record<string, ConfigField[]>>('/automation/schema')))
  }
  async function loadEvents(limit = 200): Promise<void> {
    await guarded('events', async () => (events.value = await api<DeviceEvent[]>(`/automation/events?limit=${limit}`)))
  }
  async function loadDeviceEvents(id: number): Promise<void> {
    await guarded('device-events', async () => (deviceEvents.value = await api<DeviceEvent[]>(`/automation/events?limit=50&deviceId=${id}`)))
  }
  async function loadPermissions(): Promise<void> {
    await guarded('permissions', async () => (permissions.value = await api<Permission[]>('/users/permissions')))
  }
  async function loadUsers(): Promise<void> {
    await guarded('users', async () => (users.value = await api<UserAccount[]>('/users')))
  }

  // -- Devices ------------------------------------------------------------------
  const createDevice = (body: DeviceCreate) =>
    guarded('save', async () => {
      const created = replace(await api<AutomationDevice>('/automation/devices', { method: 'POST', body }))
      await loadDevices()
      return created
    })
  const updateDevice = (id: number, body: DeviceUpdate) =>
    guarded(`save:${id}`, async () => {
      const device = replace(await api<AutomationDevice>(`/automation/devices/${id}`, { method: 'PATCH', body }))
      await loadDevices()
      return device
    })
  const deleteDevice = (id: number) =>
    guarded(`delete:${id}`, async () => {
      await api(`/automation/devices/${id}`, { method: 'DELETE' })
      await loadDevices()
      return true
    })
  const control = (id: number, body: DeviceControl) =>
    guarded(`control:${id}`, async () => replace(await api<AutomationDevice>(`/automation/devices/${id}/control`, { method: 'POST', body })))
  const action = (id: number, name: DeviceAction) =>
    guarded(`action:${id}`, async () =>
      replace(await api<AutomationDevice>(`/automation/devices/${id}/actions`, { method: 'POST', body: { action: name } })),
    )

  // -- Pairing ------------------------------------------------------------------
  async function loadPairing(gatewayId: number): Promise<void> {
    try {
      pairings.value = { ...pairings.value, [gatewayId]: await api<PairingSession>(`/automation/pairing/${gatewayId}`) }
    } catch {
      pairings.value = { ...pairings.value, [gatewayId]: null }
    }
  }
  const startPairing = (gatewayId: number) =>
    guarded(`pairing:${gatewayId}`, async () => {
      const session = await api<PairingSession>('/automation/pairing', { method: 'POST', body: { gatewayId, durationSeconds: 120 } })
      pairings.value = { ...pairings.value, [gatewayId]: session }
    })
  const stopPairing = (gatewayId: number) =>
    guarded(`pairing:${gatewayId}`, async () => {
      await api(`/automation/pairing/${gatewayId}`, { method: 'DELETE' })
      pairings.value = { ...pairings.value, [gatewayId]: null }
    })
  const acceptCandidate = (gatewayId: number, candidateId: string, name: string, room: string) =>
    guarded(`pairing:${gatewayId}`, async () => {
      await api(`/automation/pairing/${gatewayId}/accept`, { method: 'POST', body: { candidateId, name, room } })
      await Promise.all([loadPairing(gatewayId), loadDevices()])
    })

  // -- Users --------------------------------------------------------------------
  const createUser = (body: UserCreate) =>
    guarded('user-save', async () => {
      await api('/users', { method: 'POST', body })
      await loadUsers()
      return true
    })
  const updateUser = (username: string, body: UserUpdate) =>
    guarded(`user:${username}`, async () => {
      await api(`/users/${enc(username)}`, { method: 'PATCH', body })
      await loadUsers()
      return true
    })
  const deleteUser = (username: string) =>
    guarded(`user:${username}`, async () => {
      await api(`/users/${enc(username)}`, { method: 'DELETE' })
      await loadUsers()
      return true
    })

  return {
    devices,
    summary,
    schema,
    events,
    deviceEvents,
    pairings,
    permissions,
    users,
    error,
    gateways,
    byId,
    isBusy,
    loadDevices,
    loadSchema,
    loadEvents,
    loadDeviceEvents,
    loadPermissions,
    loadUsers,
    createDevice,
    updateDevice,
    deleteDevice,
    control,
    action,
    loadPairing,
    startPairing,
    stopPairing,
    acceptCandidate,
    createUser,
    updateUser,
    deleteUser,
  }
})
