import { expect, test } from '@playwright/test'
import { E2E_ADMIN, E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

test('settings are only available to administrators', async ({ page }) => {
  await login(page, E2E_VIEWER)
  await expect(page.getByTestId('nav-settings')).toHaveCount(0)
  await page.goto('/settings')
  await expect(page).toHaveURL(/forbidden/)
})

test('admin changes a value live and resets it', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.goto('/settings')
  await expect(page.getByTestId('integration-process')).toBeVisible()
  await expect(page.getByTestId('infrastructure')).toContainText('DATABASE_URL')

  await page.getByTestId('edit-process').click()
  const field = page.getByTestId('setting-PROCESS_TIME_FACTOR')
  await field.locator('input').fill('30')
  await page.getByTestId('save-process').click()
  await expect(page.getByTestId('settings-saved')).toBeVisible()
  await expect(field.getByTestId('setting-PROCESS_TIME_FACTOR-source')).toHaveText('Oberfläche')

  // Applied without restart
  await page.goto('/process')
  await expect(page.getByText('Zeitraffer ×30')).toBeVisible()

  await page.goto('/settings?tab=integrations')
  await page.getByTestId('setting-PROCESS_TIME_FACTOR-reset').click()
  await page.getByTestId('save-process').click()
  await expect(page.getByTestId('setting-PROCESS_TIME_FACTOR-source')).toHaveText('.env')

  // Invalid values are rejected by the backend with a readable message
  await page.getByTestId('setting-NETWORK_TARGETS').locator('input[role="combobox"]').fill('kein-port')
  await page.getByTestId('setting-NETWORK_TARGETS').locator('input[role="combobox"]').press('Enter')
  await page.getByTestId('save-network').click()
  await expect(page.getByTestId('settings-error')).toContainText('NETWORK_TARGETS')

  await page.getByTestId('tab-history').click()
  await expect(page.getByTestId('settings-history')).toContainText('PROCESS_TIME_FACTOR')
  expect(errors).toEqual([])
})

test('admin sets a component default that applies after reload', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.goto('/settings?tab=components')
  await page.getByTestId('components-search').locator('input').fill('Silo')
  await page.getByTestId('component-SiloLevel').click()
  await page.getByTestId('prop-unit').locator('input').fill('kg')
  await expect(page.locator('.silo__mass')).toContainText('kg') // preview
  await page.getByTestId('components-save').click()
  await expect(page.getByTestId('components-saved')).toBeVisible()

  // The process view does not set the unit of the silo: the default applies after reload
  await page.goto('/process')
  await page.reload()
  await expect(page.getByTestId('process-image').locator('.silo__mass')).toContainText('kg')

  await page.goto('/settings?tab=components')
  await page.getByRole('button', { name: 'Alle Standardwerte entfernen' }).click()
  await page.getByRole('button', { name: 'Entfernen', exact: true }).click()
  await expect(page.getByTestId('component-SiloLevel').locator('.v-badge')).toHaveCount(0)
  expect(errors).toEqual([])
})
