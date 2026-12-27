import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import AlarmList from '../src/components/AlarmList.vue'
import FreshnessIndicator from '../src/components/FreshnessIndicator.vue'
import KpiTile from '../src/components/KpiTile.vue'
import LogViewer from '../src/components/LogViewer.vue'
import PropertyList from '../src/components/PropertyList.vue'
import SetpointControl from '../src/components/SetpointControl.vue'
import Sparkline from '../src/components/Sparkline.vue'
import StatusHistoryBar from '../src/components/StatusHistoryBar.vue'
import type { AlarmEntry, LogEntry } from '../src/types'

const global = { plugins: [createVuetify({ components })] }

describe('Sparkline', () => {
  it('draws a line through all values and describes the range', () => {
    const w = mount(Sparkline, { props: { values: [1, 3, 2, 5], label: 'Load' } })
    expect(w.get('.sparkline__line').attributes('d')!.match(/[ML]/g)).toHaveLength(4)
    expect(w.attributes('aria-label')).toBe('Load last 5.0, min 1.0, max 5.0')
  })

  it('renders nothing for fewer than two values', () => {
    const w = mount(Sparkline, { props: { values: [4] } })
    expect(w.find('.sparkline__line').exists()).toBe(false)
  })
})

describe('KpiTile', () => {
  it('shows the delta in percent and colors it by direction', () => {
    const w = mount(KpiTile, { props: { label: 'Yield', value: 110, previous: 100, unit: 'kWh', locale: 'en' } })
    const delta = w.get('[data-testid="kpi-delta"]')
    expect(delta.text()).toContain('+10.0 %')
    expect(delta.classes()).toContain('kpi__delta--good')
    const cost = mount(KpiTile, { props: { label: 'Cost', value: 110, previous: 100, higherIsBetter: false } })
    expect(cost.get('[data-testid="kpi-delta"]').classes()).toContain('kpi__delta--bad')
  })

  it('handles missing values and absolute deltas', () => {
    expect(mount(KpiTile, { props: { label: 'X', value: null, previous: 3 } }).text()).toContain('–')
    const abs = mount(KpiTile, { props: { label: 'X', value: 2, previous: 3.5, deltaMode: 'absolute', unit: 'bar', locale: 'en' } })
    expect(abs.get('[data-testid="kpi-delta"]').text()).toContain('-1.5 bar')
  })
})

describe('AlarmList', () => {
  const alarms: AlarmEntry[] = [
    { id: 'a', severity: 'info', message: 'Info', time: '2026-12-20T08:00:00Z' },
    { id: 'b', severity: 'critical', message: 'Overpressure', time: '2026-12-20T07:00:00Z', source: 'P-101' },
    { id: 'c', severity: 'warning', message: 'Old warning', time: '2026-12-20T09:00:00Z', acknowledged: true },
  ]

  it('sorts unacknowledged by severity and emits acknowledge', async () => {
    const w = mount(AlarmList, { global, props: { alarms } })
    const rows = w.findAll('.alarms__row')
    expect(rows.map((r) => r.find('.alarms__message').text())).toEqual(['Overpressure', 'Info', 'Old warning'])
    await w.get('[data-testid="alarm-ack-b"]').trigger('click')
    expect(w.emitted('acknowledge')).toEqual([['b']])
    expect(w.find('[data-testid="alarm-ack-c"]').exists()).toBe(false)
  })

  it('filters by severity', async () => {
    const w = mount(AlarmList, { global, props: { alarms } })
    await w.get('[data-testid="alarm-filter-critical"]').trigger('click')
    expect(w.findAll('.alarms__row')).toHaveLength(1)
    expect(w.get('[data-testid="alarm-filter-critical"]').text()).toContain('1')
  })
})

describe('StatusHistoryBar', () => {
  it('computes availability over buckets with data', () => {
    const buckets = [
      ...Array.from({ length: 18 }, (_, i) => ({ label: `${i}:00`, state: 'ok' as const })),
      { label: '18:00', state: 'warning' as const },
      { label: '19:00', state: 'error' as const },
      { label: '20:00', state: 'unknown' as const },
    ]
    const w = mount(StatusHistoryBar, { props: { buckets, locale: 'en' } })
    expect(w.findAll('.history__bucket')).toHaveLength(21)
    expect(w.get('[data-testid="history-availability"]').text()).toBe('Availability 95.00 %')
  })
})

describe('SetpointControl', () => {
  it('requires confirmation before emitting', async () => {
    const w = mount(SetpointControl, { global, props: { modelValue: 50, actual: 48.2, step: 5, unit: '%', locale: 'en' } })
    expect(w.get('[data-testid="setpoint-actual"]').text()).toBe('48.2 %')
    await w.get('[aria-label="Setpoint +5"]').trigger('click')
    expect(w.emitted('update:modelValue')).toBeUndefined()
    await w.get('[data-testid="setpoint-apply"]').trigger('click')
    expect(w.emitted('update:modelValue')).toEqual([[55]])
  })

  it('clamps typed values to the range and step', async () => {
    const w = mount(SetpointControl, { global, props: { modelValue: 10, max: 20, step: 0.5, confirm: false } })
    const input = w.get('[data-testid="setpoint-input"]')
    await input.setValue('27,3') // fires input + change
    expect(w.emitted('update:modelValue')).toEqual([[20]])
  })
})

describe('FreshnessIndicator', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-12-20T10:00:00Z'))
  })
  afterEach(() => vi.useRealTimers())

  it('switches from live to stale to offline as time passes', async () => {
    const w = mount(FreshnessIndicator, { props: { timestamp: '2026-12-20T09:59:58Z', locale: 'en' } })
    expect(w.classes()).toContain('freshness--live')
    vi.advanceTimersByTime(15_000)
    await w.vm.$nextTick()
    expect(w.classes()).toContain('freshness--stale')
    vi.advanceTimersByTime(60_000)
    await w.vm.$nextTick()
    expect(w.classes()).toContain('freshness--offline')
    expect(w.text()).toContain('minute')
  })

  it('reports missing data', () => {
    const w = mount(FreshnessIndicator, { props: { timestamp: null } })
    expect(w.classes()).toContain('freshness--offline')
  })
})

describe('PropertyList', () => {
  it('formats values and copies on request', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.assign(navigator, { clipboard: { writeText } })
    const items = [
      { label: 'Serial', value: 'SN-4711', mono: true, copyable: true },
      { label: 'Power', value: 3.456, unit: 'kW' },
      { label: 'Online', value: true },
      { label: 'Location', value: null },
    ]
    const w = mount(PropertyList, { props: { items, locale: 'en' } })
    expect(w.findAll('dd').map((d) => d.find('span').text())).toEqual(['SN-4711', '3.46 kW', 'yes', '–'])
    await w.get('.props__copy').trigger('click')
    await Promise.resolve()
    expect(writeText).toHaveBeenCalledWith('SN-4711')
    expect(w.emitted('copy')).toEqual([['Serial', 'SN-4711']])
  })
})

describe('LogViewer', () => {
  const entries: LogEntry[] = [
    { level: 'debug', message: 'poll', source: 'modbus' },
    { level: 'info', message: 'connected', source: 'mqtt' },
    { level: 'error', message: 'timeout after 5 s', source: 'modbus' },
  ]

  it('filters by level and text', async () => {
    const w = mount(LogViewer, { props: { entries } })
    expect(w.findAll('.logs__line')).toHaveLength(3)
    await w.findAll('.logs__level')[0]!.trigger('click') // hide debug
    expect(w.findAll('.logs__line')).toHaveLength(2)
    await w.get('.logs__search').setValue('modbus')
    expect(w.findAll('.logs__line').map((l) => l.find('.logs__message').text())).toEqual(['timeout after 5 s'])
  })
})
