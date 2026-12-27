import type { GeoLocation, WeatherReport } from '@app/api'
import { api, errorMessage, safeStorage } from '@app/core'
import { defineStore } from 'pinia'
import { ref } from 'vue'

const STORAGE_KEY = 'weather.location'

export interface SelectedLocation {
  name: string
  latitude: number
  longitude: number
  countryCode?: string | null
  admin1?: string | null
}

function restore(): SelectedLocation | null {
  try {
    const raw = safeStorage.get(STORAGE_KEY)
    if (!raw) return null
    const v = JSON.parse(raw) as Partial<SelectedLocation>
    // Stored data is untrusted: validate before use
    if (typeof v.name !== 'string' || typeof v.latitude !== 'number' || typeof v.longitude !== 'number') return null
    if (Math.abs(v.latitude) > 90 || Math.abs(v.longitude) > 180) return null
    return { name: v.name.slice(0, 120), latitude: v.latitude, longitude: v.longitude, countryCode: v.countryCode ?? null, admin1: v.admin1 ?? null }
  } catch {
    return null
  }
}

export function reportQuery(location: SelectedLocation | null): string {
  if (!location) return ''
  const params = new URLSearchParams({
    lat: location.latitude.toFixed(4),
    lon: location.longitude.toFixed(4),
    name: location.name,
  })
  if (location.countryCode && /^[A-Za-z]{2}$/.test(location.countryCode)) params.set('country', location.countryCode)
  if (location.admin1) params.set('region', location.admin1.slice(0, 120))
  return `?${params.toString()}`
}

export const useWeatherStore = defineStore('weather', () => {
  const report = ref<WeatherReport | null>(null)
  const location = ref<SelectedLocation | null>(restore())
  const loading = ref(false)
  const error = ref<string | null>(null)
  let request = 0

  async function load(): Promise<void> {
    const id = ++request
    loading.value = true
    try {
      const result = await api<WeatherReport>(`/weather${reportQuery(location.value)}`, { timeoutMs: 30_000 })
      if (id === request) {
        report.value = result
        error.value = null
      }
    } catch (err) {
      if (id === request) error.value = errorMessage(err)
    } finally {
      if (id === request) loading.value = false
    }
  }

  async function select(next: GeoLocation | SelectedLocation | null): Promise<void> {
    location.value = next
      ? { name: next.name, latitude: next.latitude, longitude: next.longitude, countryCode: next.countryCode ?? null, admin1: next.admin1 ?? null }
      : null
    safeStorage.set(STORAGE_KEY, location.value ? JSON.stringify(location.value) : '')
    await load()
  }

  const search = (query: string) => api<GeoLocation[]>(`/weather/locations?q=${encodeURIComponent(query)}`)

  return { report, location, loading, error, load, select, search }
})
