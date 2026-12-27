import { expect, test } from '@playwright/test'
import { E2E_ADMIN, E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

test('viewer watches the plant without operator controls', async ({ page }) => {
  await login(page, E2E_VIEWER)
  await page.goto('/process')
  await expect(page.getByTestId('process-image')).toBeVisible()
  await expect(page.getByTestId('process-steps')).toContainText('Grundstellung')
  await expect(page.getByTestId('process-start')).toHaveCount(0)
  await expect(page.getByTestId('pid-up')).toHaveCount(0)
  await expect(page.locator('[data-testid^="bypass-"]')).toHaveCount(0)
})

test('admin starts a batch, changes a setpoint and aborts', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.goto('/process')

  // A previous run may have left a batch: bring the plant to its initial state
  const reset = page.getByTestId('process-reset')
  const abort = page.getByTestId('process-abort')
  if (await abort.isVisible()) {
    await abort.click()
    await page.getByTestId('process-abort-confirm').click()
  }
  if (await reset.isVisible()) await reset.click()

  await page.getByTestId('process-start').click()
  await expect(page.getByTestId('batch-state')).toHaveText('Läuft')
  await expect(page.getByTestId('step-s1')).toHaveClass(/seq__item--active/)
  await expect(page.getByTestId('flow-value')).not.toHaveText('0.0', { timeout: 15_000 })

  const tic = page.getByTestId('loop-TIC-101')
  const sp = tic.getByTestId('pid-sp')
  const before = await sp.textContent()
  await tic.getByTestId('pid-up').click()
  await expect(sp).not.toHaveText(before!)
  await expect(page.getByTestId('process-events')).toContainText('TIC-101: SP')

  await page.getByTestId('process-abort').click()
  await page.getByTestId('process-abort-confirm').click()
  await expect(page.getByTestId('batch-state')).toHaveText('Abgebrochen')
  await page.getByTestId('process-reset').click()
  await expect(page.getByTestId('batch-state')).not.toHaveText('Abgebrochen')
  expect(errors).toEqual([])
})
