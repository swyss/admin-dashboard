import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createI18n } from 'vue-i18n'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import SettingFieldInput from '../src/components/SettingFieldInput.vue'
import SettingsSectionCard from '../src/components/SettingsSectionCard.vue'
import messages from '../src/locales'
import { useSettingsStore } from '../src/store'

const i18n = createI18n({ legacy: false, locale: 'de', messages: { de: { settings: messages.de } } })
const global = { plugins: [createVuetify({ components }), i18n] }
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

const factor = {
  key: 'PROCESS_TIME_FACTOR',
  section: 'process',
  kind: 'int' as const,
  value: 10,
  envValue: 10,
  isSet: true,
  source: 'default' as const,
  live: true,
  restartPending: false,
  min: 1,
  max: 60,
}
const token = { ...factor, key: 'HA_TOKEN', kind: 'secret' as const, value: null, envValue: null, source: 'ui' as const, min: null, max: null }

describe('SettingFieldInput', () => {
  it('emits numbers and shows source, range and restart hints', async () => {
    const w = mount(SettingFieldInput, { props: { field: { ...factor, live: false }, draft: undefined, secretsWritable: true }, global })
    expect(w.text()).toContain('Zeitraffer')
    expect(w.text()).toContain('Bereich 1 – 60')
    expect(w.text()).toContain('Neustart nötig')
    await w.get('input').setValue('25')
    expect(w.emitted('change')?.at(-1)).toEqual([25])
  })

  it('never shows a secret and can reset an override', async () => {
    const w = mount(SettingFieldInput, { props: { field: token, draft: undefined, secretsWritable: true }, global })
    expect((w.get('input').element as HTMLInputElement).value).toBe('')
    expect(w.get('input').attributes('type')).toBe('password')
    await w.get('[data-testid="setting-HA_TOKEN-reset"]').trigger('click')
    expect(w.emitted('change')?.at(-1)).toEqual([null])
    const locked = mount(SettingFieldInput, { props: { field: token, draft: undefined, secretsWritable: false }, global })
    expect(locked.text()).toContain('SETTINGS_SECRET_KEY fehlt')
  })
})

describe('SettingsSectionCard', () => {
  it('collects only changed fields and clears the draft after a successful save', async () => {
    const section = { id: 'process', fields: [factor, { ...factor, key: 'PROCESS_HOLD_SECONDS', value: 120, envValue: 120, min: 10, max: 3600 }] }
    const w = mount(SettingsSectionCard, { props: { section, secretsWritable: true, saving: false }, global, attachTo: document.body })
    await w.findAll('input')[0]!.setValue('20')
    expect(w.text()).toContain('1 Änderung')
    await w.get('[data-testid="save-process"]').trigger('submit')
    await new Promise((r) => setTimeout(r, 0))
    const [values, done] = w.emitted('save')![0] as [Record<string, unknown>, (ok: boolean) => void]
    expect(values).toEqual({ PROCESS_TIME_FACTOR: 20 })
    done(true)
    await w.vm.$nextTick()
    expect(w.text()).toContain('keine Änderungen')
    w.unmount()
  })
})

describe('settings store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('saves overrides and component defaults', async () => {
    const calls: string[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string, init?: RequestInit) => {
        calls.push(`${init?.method ?? 'GET'} ${url} ${init?.body ?? ''}`)
        if (url.endsWith('/settings/components')) return Promise.resolve(json({}))
        if (url.includes('/settings/components/')) return Promise.resolve(json({ RadialGauge: { size: 200 } }))
        return Promise.resolve(json({ sections: [{ id: 'process', fields: [factor] }], infrastructure: [], integrations: [], secretsWritable: true, restartRequired: [] }))
      }),
    )
    const store = useSettingsStore()
    await store.load()
    expect(store.fields.get('PROCESS_TIME_FACTOR')?.value).toBe(10)
    expect(await store.save({ PROCESS_TIME_FACTOR: 20, HA_TOKEN: null })).toBe(true)
    expect(calls).toContain('PUT /api/v1/settings {"values":{"PROCESS_TIME_FACTOR":20,"HA_TOKEN":null}}')
    await store.saveComponent('RadialGauge', { size: 200 })
    expect(store.components).toEqual({ RadialGauge: { size: 200 } })
  })

  it('keeps the error message of a rejected change', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json({ error: { code: 'INVALID_SETTINGS', message: 'WEATHER_LATITUDE: too large' } }, 400))))
    const store = useSettingsStore()
    expect(await store.save({ WEATHER_LATITUDE: 200 })).toBe(false)
    expect(store.error).toContain('WEATHER_LATITUDE')
  })
})
