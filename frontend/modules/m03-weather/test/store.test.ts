import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { reportQuery, useWeatherStore } from '../src/store'

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

describe('weather store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })
  afterEach(() => vi.unstubAllGlobals())

  it('builds a validated query', () => {
    expect(reportQuery(null)).toBe('')
    const q = reportQuery({ name: 'Bern & Co', latitude: 46.948, longitude: 7.4474, countryCode: 'CH', admin1: 'Bern' })
    expect(q).toBe('?lat=46.9480&lon=7.4474&name=Bern+%26+Co&country=CH&region=Bern')
    expect(reportQuery({ name: 'x', latitude: 1, longitude: 2, countryCode: 'C<H' })).not.toContain('country')
  })

  it('loads the report and remembers the selected location', async () => {
    const fetchMock = vi.fn(() => Promise.resolve(json({ location: { name: 'Bern' }, sources: [] })))
    vi.stubGlobal('fetch', fetchMock)
    const store = useWeatherStore()
    await store.select({ name: 'Bern', latitude: 46.95, longitude: 7.45, countryCode: 'CH', admin1: 'Bern' })
    expect(String((fetchMock.mock.calls[0] as unknown[])[0])).toContain('/api/v1/weather?lat=46.9500')
    expect(JSON.parse(localStorage.getItem('weather.location')!).name).toBe('Bern')
    expect(store.report?.location.name).toBe('Bern')
  })

  it('ignores tampered storage and reports errors', async () => {
    localStorage.setItem('weather.location', JSON.stringify({ name: 'x', latitude: 999, longitude: 0 }))
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(json({ error: { code: 'WEATHER_DISABLED', message: 'disabled' } }, 404))))
    const store = useWeatherStore()
    expect(store.location).toBeNull()
    await store.load()
    expect(store.error).toBe('disabled')
  })
})
