import type { ActivityDay, Alarm, Device, Kpi, TelemetryPoint } from '@app/api'
import { api, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export const useDashboardStore = defineStore('dashboard', () => {
  const kpis = ref<Kpi | null>(null)
  const devices = ref<Device[]>([])
  const alarms = ref<Alarm[]>([])
  const activity = ref<ActivityDay[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)
  const pendingAck = ref(new Set<string>())

  const activeAlarms = computed(() => alarms.value.filter((a) => !a.acknowledged))

  async function load(): Promise<void> {
    loading.value = true
    error.value = null
    try {
      const [k, d, a, act] = await Promise.all([
        api<Kpi>('/dashboard/kpis'),
        api<Device[]>('/devices'),
        api<Alarm[]>('/alarms'),
        api<ActivityDay[]>('/activity'),
      ])
      kpis.value = k
      devices.value = d
      alarms.value = a
      activity.value = act
    } catch (err) {
      error.value = errorMessage(err)
    } finally {
      loading.value = false
    }
  }

  /** Lightweight refresh of fast-changing data (polling). */
  async function refresh(): Promise<void> {
    try {
      const [k, a, d] = await Promise.all([api<Kpi>('/dashboard/kpis'), api<Alarm[]>('/alarms'), api<Device[]>('/devices')])
      kpis.value = k
      alarms.value = a
      devices.value = d
    } catch {
      // Keep last known data; the next poll retries.
    }
  }

  /** Telemetry history of the last 30 minutes; empty while it is unavailable. */
  async function loadHistory(points: number): Promise<TelemetryPoint[]> {
    try {
      return await api<TelemetryPoint[]>(`/telemetry/history?minutes=30&points=${points}`)
    } catch {
      // InfluxDB may be temporarily unavailable (503); the live stream fills the trend anyway
      return []
    }
  }

  async function acknowledge(id: string): Promise<void> {
    if (pendingAck.value.has(id)) return
    pendingAck.value.add(id)
    try {
      const updated = await api<Alarm>(`/alarms/${encodeURIComponent(id)}/ack`, { method: 'POST' })
      alarms.value = alarms.value.map((a) => (a.id === id ? updated : a))
      if (kpis.value) kpis.value = { ...kpis.value, activeAlarms: activeAlarms.value.length }
    } finally {
      pendingAck.value.delete(id)
    }
  }

  return { kpis, devices, alarms, activity, loading, error, pendingAck, activeAlarms, load, refresh, loadHistory, acknowledge }
})
