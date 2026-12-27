import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import AuditTimeline from '../src/components/AuditTimeline.vue'
import DeviceConfigForm from '../src/components/DeviceConfigForm.vue'
import DeviceStatusChip from '../src/components/DeviceStatusChip.vue'
import DeviceTree from '../src/components/DeviceTree.vue'
import PairingPanel from '../src/components/PairingPanel.vue'
import PermissionMatrix from '../src/components/PermissionMatrix.vue'

const global = { plugins: [createVuetify({ components })] }
const devices = [
  { id: 1, name: 'Zigbee', kind: 'gateway' as const, protocol: 'zigbee', gatewayId: null, status: 'online' as const },
  { id: 2, name: 'Lampe', kind: 'actuator' as const, protocol: 'zigbee', gatewayId: 1, room: 'Wohnzimmer', status: 'online' as const },
  { id: 3, name: 'Panel', kind: 'viewer' as const, protocol: 'wifi', gatewayId: null, status: 'offline' as const },
]

describe('DeviceTree', () => {
  it('groups by gateway, filters and selects', async () => {
    const w = mount(DeviceTree, { props: { devices } })
    expect(w.findAll('.dtree__group')).toHaveLength(2)
    expect(w.text()).toContain('Direct (IP / MQTT)')
    await w.get('[data-testid="tree-2"]').trigger('click')
    expect(w.emitted('select')).toEqual([[2]])
    await w.setProps({ filter: 'wohn' })
    expect(w.findAll('.dtree__item--child')).toHaveLength(1)
    await w.get('.dtree__toggle').trigger('click')
    expect(w.findAll('.dtree__item--child')).toHaveLength(0)
  })

  it('labels the status', () => {
    expect(mount(DeviceStatusChip, { props: { status: 'offline', labels: { offline: 'Getrennt' } } }).text()).toBe('Getrennt')
  })
})

describe('DeviceConfigForm', () => {
  const fields = [
    { key: 'brightness', type: 'int' as const, default: 70, min: 0, max: 100 },
    { key: 'dashboard', type: 'select' as const, default: 'home', options: ['home', 'weather'] },
    { key: 'kiosk', type: 'bool' as const, default: true },
  ]

  it('validates and emits only changed values', async () => {
    const w = mount(DeviceConfigForm, { global, props: { fields, modelValue: { brightness: 70, dashboard: 'home', kiosk: true } } })
    const save = () => w.get('[data-testid="cfg-save"]')
    expect(save().attributes('disabled')).toBeDefined()
    await w.get('[data-testid="cfg-brightness"]').setValue('140')
    expect(w.text()).toContain('0 – 100')
    expect(save().attributes('disabled')).toBeDefined()
    await w.get('[data-testid="cfg-brightness"]').setValue('40')
    await w.get('[data-testid="cfg-dashboard"]').setValue('weather')
    await w.get('form').trigger('submit')
    expect(w.emitted('save')).toEqual([[{ brightness: 40, dashboard: 'weather' }]])
  })

  it('is read-only for viewers', () => {
    const w = mount(DeviceConfigForm, { global, props: { fields, modelValue: { brightness: 70, dashboard: 'home', kiosk: true }, readonly: true } })
    expect(w.find('[data-testid="cfg-save"]').exists()).toBe(false)
    expect(w.get('[data-testid="cfg-kiosk"]').attributes('disabled')).toBeDefined()
  })
})

describe('PairingPanel', () => {
  it('shows candidates while active and emits accept', async () => {
    const candidates = [{ id: 'ab12', kind: 'sensor' as const, protocol: 'zigbee', manufacturer: 'Aqara', model: 'T1', address: '0x1', rssi: -60 }]
    const expiresAt = new Date(Date.now() + 60_000).toISOString()
    const w = mount(PairingPanel, { global, props: { gatewayName: 'Zigbee', expiresAt, candidates } })
    expect(w.get('[data-testid="pairing-remaining"]').text()).toMatch(/^(59|60) s remaining$/)
    expect(w.findAll('.pairing__bar--on')).toHaveLength(3)
    await w.get('[data-testid="candidate-accept-ab12"]').trigger('click')
    expect(w.emitted('accept')).toEqual([['ab12', 'Aqara T1', '']])
    w.unmount()
  })

  it('offers to start when inactive', async () => {
    const w = mount(PairingPanel, { global, props: { gatewayName: 'Zigbee', expiresAt: null, candidates: [] } })
    await w.get('[data-testid="pairing-start"]').trigger('click')
    expect(w.emitted('start')).toHaveLength(1)
    w.unmount()
  })
})

describe('PermissionMatrix / AuditTimeline', () => {
  it('marks granted permissions', () => {
    const w = mount(PermissionMatrix, {
      props: { permissions: [{ key: 'devices.control', roles: ['admin', 'controller'] }], roles: ['admin', 'controller', 'viewer'] },
    })
    expect(w.find('[data-testid="perm-devices.control-controller"] .perms__yes').exists()).toBe(true)
    expect(w.get('[data-testid="perm-devices.control-viewer"]').text()).toBe('–')
  })

  it('groups events by day', () => {
    const events = [
      { id: 2, at: '2026-12-20T10:00:00Z', actor: 'admin', action: 'control', level: 'info' as const, message: 'on=true', subject: 'Lampe' },
      { id: 1, at: '2026-12-19T09:00:00Z', actor: 'system', action: 'restart', level: 'warning' as const, message: 'Neustart' },
    ]
    const w = mount(AuditTimeline, { props: { events, actionLabels: { control: 'Steuerung' }, timeZone: 'UTC', locale: 'en' } })
    expect(w.findAll('.audit__day')).toHaveLength(2)
    expect(w.text()).toContain('Steuerung')
    expect(w.findAll('.audit__item--warning')).toHaveLength(1)
  })
})
