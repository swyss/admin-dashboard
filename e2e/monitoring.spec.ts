import { expect, test } from '@playwright/test'
import { E2E_ADMIN, E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

test('network dashboard probes the configured target', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.getByTestId('nav-network').click()
  const probe = page.getByTestId('probe-Backend')
  await expect(probe).toBeVisible()
  await page.getByTestId('probe-now').click()
  await expect(probe.locator('.probes__led--ok, .probes__led--warning')).toBeVisible()
  await expect(page.locator('.ifaces__row').first()).toBeVisible()
  expect(errors).toEqual([])
})

test('system dashboard shows resources and data stores', async ({ page }) => {
  await login(page, E2E_VIEWER)
  await page.goto('/system')
  await expect(page.getByTestId('kpi-cpu')).toBeVisible()
  const stores = page.getByTestId('system-datastores')
  await expect(stores.getByTestId('store-postgres')).toContainText(/Verfügbar|Available/)
  await expect(stores.getByTestId('store-redis')).toContainText(/Verfügbar|Available/)
  // Process names are for administrators only
  await expect(page.locator('table.procs')).toHaveCount(0)
})
