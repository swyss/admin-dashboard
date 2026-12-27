import { expect, test } from '@playwright/test'
import { E2E_ADMIN, E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

test('dashboard receives live telemetry', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_VIEWER)
  await expect(page.getByTestId('stream-status')).toContainText(/Live/)
  await expect(page.getByTestId('device-table').locator('tbody tr')).toHaveCount(8)
  await expect(page.locator('[role="meter"]').first()).toBeVisible()
  expect(errors).toEqual([])
})

test('viewer cannot acknowledge alarms', async ({ page }) => {
  await login(page, E2E_VIEWER)
  const ack = page.getByTestId('alarm-list').locator('[data-testid^="alarm-ack-"]').first()
  await expect(ack).toBeDisabled()
})

test('admin acknowledges an alarm', async ({ page }) => {
  await login(page, E2E_ADMIN)
  const list = page.getByTestId('alarm-list')
  const buttons = list.locator('[data-testid^="alarm-ack-"]')
  const before = await buttons.count()
  expect(before).toBeGreaterThan(0)
  await buttons.first().click()
  await expect(buttons).toHaveCount(before - 1)
})

test('theme and language switch persist', async ({ page }) => {
  await login(page, E2E_ADMIN)
  await page.getByTestId('locale-menu').click()
  await page.getByTestId('locale-de').click()
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible()
  await expect(page.getByTestId('nav-showcase')).toContainText('Komponenten-Showcase')

  const isDark = () => page.locator('.v-application').evaluate((el) => el.classList.contains('v-theme--dark'))
  const initial = await isDark()
  await page.getByTestId('theme-toggle').click()
  expect(await isDark()).toBe(!initial)

  await page.reload()
  await expect(page.getByTestId('nav-showcase')).toContainText('Komponenten-Showcase')
  expect(await isDark()).toBe(!initial)
})
