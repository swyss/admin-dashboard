import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import AirQualityCard from '../src/components/AirQualityCard.vue'
import EntityTile from '../src/components/EntityTile.vue'
import PresenceList from '../src/components/PresenceList.vue'
import PriceForecast from '../src/components/PriceForecast.vue'
import ThermostatControl from '../src/components/ThermostatControl.vue'
import WasteSchedule from '../src/components/WasteSchedule.vue'
import WindCompass from '../src/components/WindCompass.vue'

const global = { plugins: [createVuetify({ components })] }

describe('WindCompass', () => {
  it('names the compass point and rotates the arrow to the bearing', () => {
    const w = mount(WindCompass, { props: { bearing: 240, speed: 14, gust: 31 } })
    expect(w.attributes('aria-label')).toBe('SW 240°, 14 km/h')
    expect(w.get('.compass__arrow').attributes('transform')).toBe('rotate(240 50 50)')
    expect(w.text()).toContain('Gusts 31 km/h')
  })

  it('works without direction', () => {
    const w = mount(WindCompass, { props: { bearing: null } })
    expect(w.find('.compass__arrow').exists()).toBe(false)
  })
})

describe('ThermostatControl', () => {
  it('steps the target within limits and switches modes', async () => {
    const w = mount(ThermostatControl, {
      global,
      props: { modelValue: 21, currentTemperature: 20.4, max: 21.5, action: 'heating', locale: 'en' },
    })
    expect(w.text()).toContain('Heating')
    await w.get('[data-testid="thermostat-up"]').trigger('click')
    expect(w.emitted('update:modelValue')).toEqual([[21.5]])
    await w.findAll('.thermostat__modes button').at(-1)!.trigger('click')
    expect(w.emitted('update:mode')).toEqual([['off']])
  })

  it('disables the target when off', () => {
    const w = mount(ThermostatControl, { global, props: { modelValue: 21, mode: 'off' } })
    expect(w.get('[data-testid="thermostat-target"]').text()).toBe('–')
    expect(w.get('[data-testid="thermostat-up"]').attributes('disabled')).toBeDefined()
  })
})

describe('EntityTile', () => {
  it('toggles and shows brightness', async () => {
    const w = mount(EntityTile, { global, props: { name: 'Lamp', modelValue: true, brightness: 60 } })
    expect(w.text()).toContain('On · 60 %')
    await w.get('[data-testid="entity-toggle"]').trigger('click')
    expect(w.emitted('update:modelValue')).toEqual([[false]])
  })

  it('does not toggle when unavailable', async () => {
    const w = mount(EntityTile, { global, props: { name: 'Plug', unavailable: true } })
    await w.get('[data-testid="entity-toggle"]').trigger('click')
    expect(w.emitted('update:modelValue')).toBeUndefined()
    expect(w.text()).toContain('Unavailable')
  })
})

describe('AirQualityCard', () => {
  it('rates by the worst metric and gives hints', () => {
    const w = mount(AirQualityCard, { props: { room: 'Office', co2: 1250, humidity: 35, temperature: 21.5, locale: 'en' } })
    expect(w.get('[data-testid="air-overall"]').text()).toBe('Moderate')
    expect(w.text()).toContain('Ventilate the room')
    expect(w.text()).toContain('Air is too dry')
    expect(w.findAll('.air__row')).toHaveLength(3)
  })

  it('is good within guide values', () => {
    const w = mount(AirQualityCard, { props: { co2: 650, humidity: 48, pm25: 8 } })
    expect(w.get('[data-testid="air-overall"]').text()).toBe('Good')
  })
})

describe('WasteSchedule', () => {
  it('lists upcoming pickups within the horizon', () => {
    const pickups = [
      { date: '2026-12-21', type: 'Grüngut', color: 'success' },
      { date: '2026-12-19', type: 'Papier' },
      { date: '2026-12-24', type: 'Kehricht' },
      { date: '2027-02-01', type: 'Karton' },
    ]
    const w = mount(WasteSchedule, { props: { pickups, today: '2026-12-20', locale: 'en' } })
    const rows = w.findAll('.waste__row')
    expect(rows.map((r) => r.get('.waste__type').text())).toEqual(['Grüngut', 'Kehricht'])
    expect(rows[0]!.text()).toContain('Tomorrow')
    expect(rows[0]!.classes()).toContain('waste__row--soon')
    expect(rows[1]!.text()).toContain('in 4 days')
  })
})

describe('PriceForecast', () => {
  it('finds the cheapest consecutive window', () => {
    const prices = [30, 28, 25, 12, 10, 11, 26, 31].map((price, i) => ({
      start: new Date(Date.UTC(2026, 11, 20, i)).toISOString(),
      price,
    }))
    const w = mount(PriceForecast, { props: { prices, windowHours: 3, now: prices[1]!.start, locale: 'en' } })
    expect(w.findAll('.prices__bar--window')).toHaveLength(3)
    expect(w.get('[data-testid="price-window"]').text()).toContain('11.0 Rp./kWh')
    expect(w.findAll('.prices__bar')[1]!.classes()).toContain('prices__bar--now')
  })
})

describe('PresenceList', () => {
  it('sorts persons at home first and maps states', () => {
    const persons = [
      { id: '1', name: 'Bea Muster', state: 'not_home' },
      { id: '2', name: 'Andi Muster', state: 'home', since: '2026-12-20T07:15:00Z' },
      { id: '3', name: 'Chris', state: 'Arbeit' },
    ]
    const w = mount(PresenceList, { props: { persons } })
    expect(w.findAll('.presence__name').map((n) => n.text())).toEqual(['Andi Muster', 'Bea Muster', 'Chris'])
    expect(w.findAll('[data-testid="presence-state"]').map((s) => s.text().split(' ')[0])).toEqual(['Home', 'Away', 'Arbeit'])
    expect(w.get('.presence__avatar').text()).toBe('AM')
    expect(w.text()).toContain('1 / 3 Home')
  })
})
