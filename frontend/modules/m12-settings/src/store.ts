import type { ComponentDefaults, SettingField, SettingsEvent, SettingsState } from '@app/api'
import { api, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export type SettingValue = SettingField['value']
export type PropValue = boolean | number | string

export const useSettingsStore = defineStore('settings', () => {
  const state = ref<SettingsState | null>(null)
  const events = ref<SettingsEvent[]>([])
  const components = ref<ComponentDefaults>({})
  const loading = ref(false)
  const saving = ref(false)
  const error = ref<string | null>(null)

  const fields = computed(() => new Map((state.value?.sections ?? []).flatMap((s) => s.fields.map((f) => [f.key, f] as const))))

  function fail(err: unknown): void {
    error.value = errorMessage(err)
  }

  async function load(): Promise<void> {
    loading.value = true
    try {
      const [s, c] = await Promise.all([api<SettingsState>('/settings'), api<ComponentDefaults>('/settings/components')])
      state.value = s
      components.value = c
      error.value = null
    } catch (err) {
      fail(err)
    } finally {
      loading.value = false
    }
  }

  async function loadEvents(): Promise<void> {
    try {
      events.value = await api<SettingsEvent[]>('/settings/events?limit=100')
    } catch (err) {
      fail(err)
    }
  }

  async function guarded(task: () => Promise<void>): Promise<boolean> {
    saving.value = true
    try {
      await task()
      error.value = null
      return true
    } catch (err) {
      fail(err)
      return false
    } finally {
      saving.value = false
    }
  }

  /** `null` resets a key to its .env value */
  const save = (values: Record<string, SettingValue | null>) =>
    guarded(async () => {
      state.value = await api<SettingsState>('/settings', { method: 'PUT', body: { values } })
    })

  const saveComponent = (name: string, values: Record<string, PropValue>) =>
    guarded(async () => {
      components.value = await api<ComponentDefaults>(`/settings/components/${encodeURIComponent(name)}`, {
        method: 'PUT',
        body: { values },
      })
    })

  const resetComponents = () =>
    guarded(async () => {
      await api('/settings/components', { method: 'DELETE' })
      components.value = {}
    })

  return { state, events, components, fields, loading, saving, error, load, loadEvents, save, saveComponent, resetComponents }
})
