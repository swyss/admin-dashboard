import { expect, test } from '@playwright/test'
import { E2E_ADMIN, E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

const CONTROLLER = { username: `ctrl${Date.now() % 100000}`, password: 'controller-e2e-password' }

test('viewer can inspect but not operate devices', async ({ page }) => {
  await login(page, E2E_VIEWER)
  await page.getByTestId('nav-automation').click()
  await page.locator('[data-testid^="tree-"]', { hasText: 'Stehlampe' }).click()
  await expect(page.getByTestId('device-detail')).toBeVisible()
  await expect(page.getByTestId('device-power').locator('input')).toBeDisabled()
  await expect(page.getByTestId('action-restart')).toHaveCount(0)
  await expect(page.getByTestId('cfg-save')).toHaveCount(0)
})

test('admin creates a controller who can operate but not configure', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.goto('/automation')
  await page.getByTestId('tab-users').click()
  await page.getByTestId('user-add').click()
  await page.getByTestId('user-username').locator('input').fill(CONTROLLER.username)
  await page.getByTestId('user-display').locator('input').fill('E2E Controller')
  await page.getByTestId('user-role').click()
  await page.getByRole('option', { name: 'Controller' }).click()
  await page.getByTestId('user-password').locator('input').fill(CONTROLLER.password)
  await page.getByTestId('user-save').click()
  await expect(page.getByTestId('users-card')).toContainText(CONTROLLER.username)

  // Controller session
  await page.getByTestId('user-menu').click()
  await page.getByTestId('logout').click()
  await login(page, CONTROLLER)
  await page.goto('/automation')
  await page.locator('[data-testid^="tree-"]', { hasText: 'Stehlampe' }).click()
  const power = page.getByTestId('device-power').locator('input')
  await expect(power).toBeEnabled()
  await power.click()
  await expect(power).toBeChecked()
  await expect(page.getByTestId('action-identify')).toBeVisible()
  await expect(page.getByTestId('device-enabled')).toHaveCount(0)
  await expect(page.getByTestId('cfg-save')).toHaveCount(0)

  await page.getByTestId('tab-log').click()
  await expect(page.getByTestId('automation-log')).toContainText(CONTROLLER.username)
  expect(errors).toEqual([])
})
