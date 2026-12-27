import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import AirQualityIndex from '../src/components/AirQualityIndex.vue'
import Barometer from '../src/components/Barometer.vue'
import DailyForecast from '../src/components/DailyForecast.vue'
import ForecastComparison from '../src/components/ForecastComparison.vue'
import HourlyForecast from '../src/components/HourlyForecast.vue'
import LocationSearch from '../src/components/LocationSearch.vue'
import PollenForecast from '../src/components/PollenForecast.vue'
import SourceStatusList from '../src/components/SourceStatusList.vue'
import SunTimes from '../src/components/SunTimes.vue'
import TimeSeriesChart from '../src/components/TimeSeriesChart.vue'
import UvIndexMeter from '../src/components/UvIndexMeter.vue'
import WeatherNow from '../src/components/WeatherNow.vue'
import WeatherWarnings from '../src/components/WeatherWarnings.vue'
import { aqiBand, moonAge, pollenLevel, pressureTendency, uvCategory } from '../src/utils/environment'

const global = { plugins: [createVuetify({ components })] }
const hours = Array.from({ length: 6 }, (_, i) => ({
  time: `2026-12-20T${String(10 + i).padStart(2, '0')}:00:00Z`,
  temperature: 2 + i,
  apparentTemperature: i,
  precipitation: i === 2 ? 1.2 : 0,
  precipitationProbability: i * 15,
  condition: 'rainy' as const,
}))

describe('classification helpers', () => {
  it('maps values to official bands', () => {
    expect([10, 20, 21, 55, 99, 150].map(aqiBand)).toEqual([0, 0, 1, 2, 4, 5])
    expect([1, 3, 6.4, 9, 11].map(uvCategory)).toEqual(['low', 'moderate', 'high', 'veryHigh', 'extreme'])
    expect(pollenLevel('birch', 0)).toBe(0)
    expect(pollenLevel('birch', 60)).toBe(3)
    expect(pollenLevel('grass', 120)).toBe(4)
    expect(pollenLevel('grass', null)).toBe(-1)
    expect(pressureTendency(1.5)).toBe('rising')
    expect(pressureTendency(-0.4)).toBe('steady')
  })

  it('computes the moon age (full moon 2026-12-24)', () => {
    const age = moonAge(new Date(Date.UTC(2026, 11, 24, 1, 28)))
    expect(Math.abs(age - 29.53 / 2)).toBeLessThan(1)
  })
})

describe('TimeSeriesChart', () => {
  it('draws lines, bars and a tooltip', async () => {
    const w = mount(TimeSeriesChart, {
      props: {
        times: hours.map((h) => h.time),
        series: [
          { name: 'Temp', values: [1, 2, null, 4, 5, 6] },
          { name: 'Rain', values: [0, 1, 2, 0, 0, 1], type: 'bar', axis: 'right' },
        ],
        label: 'Test',
      },
    })
    expect(w.findAll('path.tsc__line')).toHaveLength(1)
    // Line breaks at the missing value: two subpaths
    expect(w.get('path.tsc__line').attributes('d')!.match(/M/g)).toHaveLength(2)
    expect(w.findAll('rect')).toHaveLength(6)
    expect(w.attributes('aria-label')).toContain('Temp 1.0 to 6.0')
    await w.get('svg').trigger('pointermove', { clientX: 300 })
    expect(w.find('[data-testid="chart-tooltip"]').exists()).toBe(true)
  })
})

describe('WeatherNow / HourlyForecast / DailyForecast', () => {
  it('renders the current conditions', () => {
    const w = mount(WeatherNow, {
      props: { data: { condition: 'rainy', temperature: 3.4, apparentTemperature: 0.2, visibility: 14000 }, location: 'Zürich', locale: 'en' },
    })
    expect(w.get('[data-testid="weather-now-temp"]').text()).toBe('3.4°C')
    expect(w.text()).toContain('14.0 km')
  })

  it('hides low precipitation probabilities', () => {
    const w = mount(HourlyForecast, { props: { hours, locale: 'en' } })
    expect(w.findAll('.hourly__item')).toHaveLength(6)
    expect(w.findAll('.hourly__prob--hidden')).toHaveLength(1)
  })

  it('scales the temperature bars over all days', () => {
    const days = [
      { date: '2026-12-20', temperatureMin: -2, temperatureMax: 4 },
      { date: '2026-12-21', temperatureMin: 0, temperatureMax: 8 },
    ]
    const w = mount(DailyForecast, { props: { days, todayLabel: 'Heute' } })
    const bars = w.findAll('.daily__bar')
    expect(bars[0]!.attributes('style')).toContain('left: 0%')
    expect(bars[1]!.attributes('style')).toContain('width: 80%')
    expect(w.text()).toContain('Heute')
  })
})

describe('AirQualityIndex / UvIndexMeter / PollenForecast', () => {
  it('shows AQI band and pollutants', () => {
    const w = mount(AirQualityIndex, { props: { index: 34, pollutants: [{ key: 'pm2_5', label: 'PM2.5', index: 34, value: 11.8 }] } })
    expect(w.get('[data-testid="aqi-band"]').text()).toBe('Fair')
    expect(w.findAll('.aqi__row')).toHaveLength(1)
  })

  it('shows the UV category', () => {
    expect(mount(UvIndexMeter, { props: { value: 8.2, max: 9 } }).get('[data-testid="uv-category"]').text()).toBe('Very high')
  })

  it('lists only species with pollen', () => {
    const w = mount(PollenForecast, { props: { days: [{ date: '2026-04-10', birch: 120, grass: 0 }, { date: '2026-04-11', birch: 8 }] } })
    expect(w.findAll('tbody tr')).toHaveLength(1)
    expect(w.get('[data-testid="pollen-birch-0"]').text()).toBe('High')
    expect(w.get('[data-testid="pollen-birch-1"]').text()).toBe('Low')
    expect(mount(PollenForecast, { props: { days: [] } }).text()).toContain('No pollen data')
  })
})

describe('SunTimes / Barometer', () => {
  it('places the sun on the arc and names the moon phase', () => {
    const w = mount(SunTimes, {
      props: { sunrise: '2026-12-24T07:00:00Z', sunset: '2026-12-24T15:00:00Z', now: '2026-12-24T11:00:00Z', timeZone: 'UTC', locale: 'en' },
    })
    const sun = w.get('[data-testid="sun-position"]')
    expect(Number(sun.attributes('cx'))).toBeCloseTo(50)
    expect(Number(sun.attributes('cy'))).toBeCloseTo(10)
    expect(w.get('[data-testid="moon-phase"]').text()).toBe('Full moon')
    expect(w.text()).toContain('8h 0m')
  })

  it('shows the pressure tendency', () => {
    const w = mount(Barometer, { props: { value: 1012, change: -2.4, locale: 'en' } })
    expect(w.get('[data-testid="baro-tendency"]').text()).toContain('Falling')
  })
})

describe('WeatherWarnings / ForecastComparison / SourceStatusList', () => {
  it('sorts by severity and only links https', () => {
    const w = mount(WeatherWarnings, {
      props: {
        warnings: [
          { id: '1', event: 'Frost', headline: 'Frost', severity: 'minor', url: 'javascript:alert(1)' },
          { id: '2', event: 'Wind', headline: 'Sturm', severity: 'severe', description: 'Böen' },
        ],
      },
    })
    expect(w.findAll('article')[0]!.attributes('data-testid')).toBe('warning-severe')
    expect(w.find('a').exists()).toBe(false)
    expect(mount(WeatherWarnings, { props: { warnings: [] } }).find('[data-testid="warnings-empty"]').exists()).toBe(true)
  })

  it('aligns providers and reports the spread', () => {
    const w = mount(ForecastComparison, {
      props: {
        sources: [
          { source: 'a', name: 'A', points: [{ time: '2026-12-20T10:00:00Z', temperature: 2 }, { time: '2026-12-20T11:00:00Z', temperature: 3 }] },
          { source: 'b', name: 'B', points: [{ time: '2026-12-20T11:00:00Z', temperature: 4.5 }] },
        ],
        locale: 'en',
      },
    })
    expect(w.get('[data-testid="comparison-spread"]').text()).toBe('Largest difference: 1.5 °C')
  })

  it('shows provider state and attribution', () => {
    const w = mount(SourceStatusList, {
      props: {
        sources: [
          { id: 'open-meteo', name: 'Open-Meteo', ok: true, stale: true, error: 'HTTP 503', attribution: 'CC BY 4.0', url: 'https://open-meteo.com/' },
        ],
      },
    })
    expect(w.text()).toContain('Cached · HTTP 503')
    expect(w.get('a').attributes('rel')).toBe('noopener noreferrer')
  })
})

describe('LocationSearch', () => {
  it('debounces, searches and emits the selection', async () => {
    vi.useFakeTimers()
    const search = vi.fn(async () => [{ id: 1, name: 'Bern', latitude: 46.95, longitude: 7.45, country: 'Schweiz' }])
    const w = mount(LocationSearch, { global, props: { search } })
    await w.get('input').setValue('Be')
    await w.get('input').setValue('Ber')
    vi.advanceTimersByTime(300)
    await flushPromises()
    expect(search).toHaveBeenCalledTimes(1)
    expect(search).toHaveBeenCalledWith('Ber')
    await w.get('[data-testid="location-results"] .v-list-item').trigger('click')
    expect(w.emitted('select')![0]![0]).toMatchObject({ name: 'Bern' })
    vi.useRealTimers()
  })
})
