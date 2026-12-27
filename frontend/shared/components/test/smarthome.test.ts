import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import BatteryIndicator from '../src/components/BatteryIndicator.vue'
import BridgePairing from '../src/components/BridgePairing.vue'
import ColorWheel from '../src/components/ColorWheel.vue'
import ConnectionCard from '../src/components/ConnectionCard.vue'
import DeviceTile from '../src/components/DeviceTile.vue'
import LightControl from '../src/components/LightControl.vue'
import LockControl from '../src/components/LockControl.vue'
import RoomCard from '../src/components/RoomCard.vue'
import SceneGrid from '../src/components/SceneGrid.vue'
import ShadeControl from '../src/components/ShadeControl.vue'
import ThermostatDial from '../src/components/ThermostatDial.vue'
import VendorBadge from '../src/components/VendorBadge.vue'
import type { SmartDeviceData } from '../src/types'
import { hexToHsv, hsvToHex, kelvinToHex } from '../src/utils/smarthome'

afterEach(() => vi.useRealTimers())

const lamp: SmartDeviceData = {
  id: 'hue:lamp',
  vendor: 'hue',
  name: 'Sofa',
  room: 'Wohnzimmer',
  kind: 'light',
  online: true,
  capabilities: ['on', 'off', 'brightness', 'color_temp', 'color'],
  state: { on: true, brightness: 63, colorTemp: 2700, colorTempMin: 2000, colorTempMax: 6500, battery: null },
}

describe('colour helpers', () => {
  it('converts between hsv and hex', () => {
    expect(hsvToHex(0, 1)).toBe('#ff0000')
    expect(hsvToHex(120, 1)).toBe('#00ff00')
    const { h, s } = hexToHsv('#3366ff')
    expect(hsvToHex(h, s)).toBe('#3366ff')
    expect(kelvinToHex(6600)).toBe('#ffffff')
    expect(kelvinToHex(2000)).toMatch(/^#ff[0-9a-f]{4}$/)
  })
})

describe('DeviceTile', () => {
  it('summarises the state and toggles', async () => {
    const w = mount(DeviceTile, { props: { device: lamp, editable: true, locale: 'en' } })
    expect(w.get('[data-testid="device-summary"]').text()).toBe('63 %')
    expect(w.classes()).toContain('dtile--lit')
    await w.get('[data-testid="toggle-hue:lamp"]').trigger('click')
    expect(w.emitted('toggle')).toEqual([[false]])
    await w.get('.dtile__main').trigger('click')
    expect(w.emitted('open')).toHaveLength(1)
  })

  it('shows sensors, offline devices and hides the switch for viewers', () => {
    const sensor: SmartDeviceData = {
      ...lamp,
      id: 'st:s',
      vendor: 'smartthings',
      kind: 'sensor',
      capabilities: [],
      state: { temperature: 19.86, humidity: 51, motion: true, battery: 8 },
    }
    const w = mount(DeviceTile, { props: { device: sensor, locale: 'en', labels: { motion: 'Bewegung' } } })
    expect(w.get('[data-testid="device-summary"]').text()).toBe('19.9 °C · 51 %rF · Bewegung')
    expect(w.classes()).toContain('dtile--alert')
    expect(w.find('.battery--critical').exists()).toBe(true)
    expect(mount(DeviceTile, { props: { device: lamp } }).find('.dtile__toggle').exists()).toBe(false)
    const offline = mount(DeviceTile, { props: { device: { ...lamp, online: false }, editable: true } })
    expect(offline.get('[data-testid="device-summary"]').text()).toBe('Offline')
    expect(offline.get('.dtile__toggle').attributes('disabled')).toBeDefined()
  })
})

describe('LightControl', () => {
  it('emits commands for power, brightness, white and colour', async () => {
    const w = mount(LightControl, { props: { state: lamp.state, capabilities: lamp.capabilities } })
    await w.get('[data-testid="light-power"]').trigger('click')
    // setValue fires input and change (the commit event)
    await w.get('[data-testid="light-brightness"]').setValue('40')
    await w.get('[data-testid="light-kelvin"]').setValue('4000')
    await w.get('[data-testid="swatch-007aff"]').trigger('click')
    expect(w.emitted('command')).toEqual([
      [{ type: 'off' }],
      [{ type: 'brightness', value: 40 }],
      [{ type: 'color_temp', value: 4000 }],
      [{ type: 'color', value: '#007aff' }],
    ])
  })

  it('shows only supported controls', () => {
    const w = mount(LightControl, { props: { state: { on: false }, capabilities: ['on', 'off'] } })
    expect(w.find('[data-testid="light-brightness"]').exists()).toBe(false)
    expect(w.find('[data-testid="color-wheel"]').exists()).toBe(false)
  })
})

describe('ColorWheel', () => {
  it('changes hue and saturation with the keyboard', async () => {
    const w = mount(ColorWheel, { props: { modelValue: '#ff0000' } })
    await w.trigger('keydown', { key: 'ArrowRight' })
    await w.trigger('keydown', { key: 'ArrowDown' })
    const [[first], [second]] = w.emitted('update:modelValue') as [[string], [string]]
    expect(hexToHsv(first).h).toBeCloseTo(10, 0)
    expect(hexToHsv(second).s).toBeCloseTo(0.9, 2)
    const disabled = mount(ColorWheel, { props: { modelValue: '#ff0000', disabled: true } })
    await disabled.trigger('keydown', { key: 'ArrowRight' })
    expect(disabled.emitted('update:modelValue')).toBeUndefined()
  })
})

describe('ThermostatDial', () => {
  it('changes the setpoint in steps and within bounds', async () => {
    const w = mount(ThermostatDial, {
      props: { temperature: 20.5, setpoint: 34.8, mode: 'heat', modes: ['off', 'heat', 'eco'], editable: true, locale: 'en' },
    })
    expect(w.get('[data-testid="thermostat-target"]').text()).toBe('34.8')
    await w.get('[data-testid="thermostat-up"]').trigger('click')
    expect(w.emitted('update:setpoint')).toEqual([[35]])
    await w.get('[data-testid="thermostat-mode-eco"]').trigger('click')
    expect(w.emitted('update:mode')).toEqual([['eco']])
  })

  it('hides the buttons in eco and off mode', () => {
    expect(mount(ThermostatDial, { props: { setpoint: 20, mode: 'eco', editable: true } }).find('[data-testid="thermostat-up"]').exists()).toBe(false)
    const off = mount(ThermostatDial, { props: { setpoint: 20, mode: 'off', editable: true } })
    expect(off.get('[data-testid="thermostat-target"]').text()).toBe('–')
  })
})

describe('LockControl', () => {
  it('needs a second click to unlock and only with permission', async () => {
    vi.useFakeTimers()
    const w = mount(LockControl, { props: { state: 'locked', editable: true, canUnlock: true } })
    await w.get('[data-testid="lock-unlock"]').trigger('click')
    expect(w.emitted('unlock')).toBeUndefined()
    expect(w.get('[data-testid="lock-unlock"]').text()).toBe('Really unlock?')
    await w.get('[data-testid="lock-unlock"]').trigger('click')
    expect(w.emitted('unlock')).toHaveLength(1)
    // The confirmation expires
    await w.get('[data-testid="lock-unlock"]').trigger('click')
    vi.advanceTimersByTime(6000)
    await w.vm.$nextTick()
    expect(w.get('[data-testid="lock-unlock"]').text()).toBe('Unlock')
    expect(mount(LockControl, { props: { state: 'locked', editable: true } }).find('[data-testid="lock-unlock"]').exists()).toBe(false)
  })
})

describe('ShadeControl, RoomCard, SceneGrid, VendorBadge, BatteryIndicator', () => {
  it('moves the shade', async () => {
    const w = mount(ShadeControl, { props: { level: 30, editable: true } })
    expect(Number(w.get('[data-testid="shade-blind"]').attributes('height'))).toBeCloseTo(68.6, 1)
    await w.get('[data-testid="shade-open"]').trigger('click')
    await w.get('[data-testid="shade-range"]').setValue('55')
    expect(w.emitted('update:level')).toEqual([[100], [55]])
  })

  it('switches a whole room', async () => {
    const w = mount(RoomCard, { props: { name: 'Bad', devices: 3, lightsOn: 1, lightsTotal: 2, temperature: 22.4, editable: true, locale: 'en' } })
    expect(w.text()).toContain('1/2 lights on')
    expect(w.text()).toContain('22.4°')
    await w.get('[data-testid="room-toggle-Bad"]').trigger('click')
    expect(w.emitted('toggle')).toEqual([[false]])
  })

  it('groups scenes by room and activates them', async () => {
    const scenes = [
      { id: 'a', vendor: 'hue' as const, name: 'Lesen', room: 'Wohnzimmer', colors: ['#fff4e0'] },
      { id: 'b', vendor: 'smartthings' as const, name: 'Gute Nacht', room: null, colors: [] },
    ]
    const w = mount(SceneGrid, { props: { scenes, editable: true, labels: { other: 'Ganzes Haus' } } })
    expect(w.findAll('.scenes__room').map((h) => h.text())).toEqual(['Wohnzimmer', 'Ganzes Haus'])
    await w.get('[data-testid="scene-a"]').trigger('click')
    expect(w.emitted('activate')).toEqual([['a']])
    const busy = mount(SceneGrid, { props: { scenes, editable: true, busyId: 'a' } })
    expect(busy.get('[data-testid="scene-b"]').attributes('disabled')).toBeDefined()
  })

  it('names vendors in text and colours low batteries', () => {
    expect(mount(VendorBadge, { props: { vendor: 'google' } }).text()).toBe('Google Nest')
    expect(mount(VendorBadge, { props: { vendor: 'smartthings', short: true } }).text()).toBe('ST')
    expect(mount(BatteryIndicator, { props: { level: 18 } }).classes()).toContain('battery--low')
    expect(mount(BatteryIndicator, { props: { level: 100 } }).find('.mdi-battery').exists()).toBe(true)
  })
})

describe('BridgePairing and ConnectionCard', () => {
  it('guides through the link button pairing', async () => {
    vi.useFakeTimers()
    const w = mount(BridgePairing, { props: { candidates: [{ id: 'ecb5fa', host: '192.168.1.20' }] } })
    await w.setProps({ candidates: [{ id: 'ecb5fa', host: '192.168.1.21' }] })
    expect((w.get('[data-testid="pairing-host"]').element as HTMLInputElement).value).toBe('192.168.1.21')
    await w.get('[data-testid="pairing-pressed"]').trigger('click')
    expect(w.get('[data-testid="pairing-countdown"]').text()).toBe('30 s left')
    vi.advanceTimersByTime(5000)
    await w.vm.$nextTick()
    expect(w.get('[data-testid="pairing-countdown"]').text()).toBe('25 s left')
    await w.get('[data-testid="pairing-connect"]').trigger('click')
    expect(w.emitted('pair')).toEqual([['192.168.1.21']])
    await w.get('[data-testid="pairing-host"]').setValue('bad host/')
    expect(w.get('[data-testid="pairing-connect"]').attributes('disabled')).toBeDefined()
  })

  it('shows the connection and its actions', async () => {
    const soon = new Date(Date.now() + 3600 * 1000).toISOString()
    const w = mount(ConnectionCard, {
      props: { vendor: 'smartthings', state: 'connected', devices: 7, tokenExpiresAt: soon, authMode: 'oauth', canManage: true },
    })
    expect(w.get('[data-testid="connection-state"]').text()).toBe('Connected')
    expect(w.find('.conn__warn').exists()).toBe(true)
    await w.get('[data-testid="connection-disconnect-smartthings"]').trigger('click')
    expect(w.emitted('disconnect')).toHaveLength(1)
    const fresh = mount(ConnectionCard, { props: { vendor: 'hue', state: 'unconfigured', canManage: true } })
    expect(fresh.get('[data-testid="connection-connect-hue"]').text()).toBe('Connect')
    expect(fresh.find('[data-testid="connection-disconnect-hue"]').exists()).toBe(false)
    expect(mount(ConnectionCard, { props: { vendor: 'hue', state: 'connected' } }).find('.conn__actions').exists()).toBe(false)
  })
})

describe('SceneGrid contrast', () => {
  it('uses dark text on light scene colours', () => {
    const w = mount(SceneGrid, {
      props: {
        scenes: [
          { id: 'l', vendor: 'hue', name: 'Lesen', colors: ['#fff4e0'] },
          { id: 'd', vendor: 'hue', name: 'Nacht', colors: ['#1a237e'] },
        ],
      },
    })
    expect(w.get('[data-testid="scene-l"]').classes()).toContain('scenes__item--light')
    expect(w.get('[data-testid="scene-d"]').classes()).not.toContain('scenes__item--light')
  })
})
