import { expect, test } from '@playwright/test'
import { E2E_ADMIN, E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

test('viewer sees rooms and devices without controls', async ({ page }) => {
  await login(page, E2E_VIEWER)
  await page.goto('/smarthome')
  await expect(page.getByTestId('room-Wohnzimmer')).toBeVisible()
  await expect(page.getByTestId('room-toggle-Wohnzimmer')).toHaveCount(0)
  await page.getByTestId('tab-devices').click()
  await expect(page.getByTestId('device-grid')).toContainText('Deckenlampe')
  await expect(page.locator('[data-testid^="toggle-demo:"]')).toHaveCount(0)
  await page.getByTestId('tab-connections').click()
  await expect(page.getByTestId('connection-hue')).toBeVisible()
  await expect(page.getByTestId('pairing-host')).toHaveCount(0)
})

test('admin controls lights, thermostat, lock and scenes', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.goto('/smarthome?tab=devices')

  // Switch a lamp from its tile
  const floor = page.getByTestId('device-demo:floor')
  const before = await floor.getByTestId('device-summary').textContent()
  await page.getByTestId('toggle-demo:floor').click()
  await expect(floor.getByTestId('device-summary')).not.toHaveText(before!)

  // Colour in the detail dialog
  await page.getByTestId('device-demo:strip').locator('.dtile__main').click()
  const dialog = page.getByTestId('device-dialog')
  await dialog.getByTestId('swatch-34c759').click()
  await expect(page.getByTestId('device-demo:strip')).toHaveAttribute('style', /#34c759/)
  await dialog.getByRole('button', { name: 'Schliessen' }).click()

  // Thermostat setpoint
  await page.getByTestId('device-demo:thermostat').locator('.dtile__main').click()
  const target = dialog.getByTestId('thermostat-target')
  const setpoint = await target.textContent()
  await dialog.getByTestId('thermostat-up').click()
  await expect(target).not.toHaveText(setpoint!)
  await dialog.getByRole('button', { name: 'Schliessen' }).click()

  // Unlock needs a confirmation click
  await page.getByTestId('device-demo:door').locator('.dtile__main').click()
  await dialog.getByTestId('lock-unlock').click()
  await dialog.getByTestId('lock-unlock').click()
  await expect(dialog.getByTestId('lock-state')).toHaveText('Entriegelt')
  await dialog.getByTestId('lock-lock').click()
  await expect(dialog.getByTestId('lock-state')).toHaveText('Verriegelt')
  await dialog.getByRole('button', { name: 'Schliessen' }).click()

  // Scene and activity log
  await page.getByTestId('tab-scenes').click()
  await page.getByTestId('scene-demo:relax').click()
  await page.getByTestId('tab-rooms').click()
  await expect(page.getByTestId('smarthome-activity')).toContainText('Entspannen: scene')
  expect(errors).toEqual([])
})

test('admin sees the connection setup', async ({ page }) => {
  await login(page, E2E_ADMIN)
  await page.goto('/smarthome?tab=connections')
  await expect(page.getByTestId('bridge-pairing')).toBeVisible()
  await expect(page.getByTestId('redirect-google').locator('input')).toHaveValue(/\/api\/v1\/smarthome\/oauth\/callback$/)
  // Google is not configured in the E2E environment: the backend explains what is missing
  await page.getByTestId('oauth-connect-google').click()
  await expect(page.getByTestId('smarthome-error')).toContainText('google')
  // The Hue bridge must be in the local network
  await page.getByTestId('pairing-host').fill('8.8.8.8')
  await page.getByTestId('pairing-connect').click()
  await expect(page.getByTestId('smarthome-error')).toContainText('local network')
})
