import { expect, test } from '@playwright/test'
import { E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

// Works with and without internet access: providers that cannot be reached are
// listed as unavailable, the page itself must stay usable.
test('weather dashboard lists its data sources', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_VIEWER)
  await page.getByTestId('nav-weather').click()
  await expect(page.getByTestId('weather-location')).toContainText('Zürich', { timeout: 30_000 })
  const sources = page.getByTestId('weather-sources')
  await expect(sources).toBeVisible()
  await expect(sources.getByTestId('source-open-meteo')).toBeVisible()
  await expect(sources.getByTestId('source-meteoalarm')).toBeVisible()
  await expect(page.getByTestId('location-search-input')).toBeVisible()
  expect(errors).toEqual([])
})
