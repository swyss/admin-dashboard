import { expect, test } from '@playwright/test'
import { E2E_ADMIN, E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

test('viewer sees the shared space read-only', async ({ page }) => {
  await login(page, E2E_VIEWER)
  await page.getByTestId('nav-relationship').click()
  await expect(page.getByTestId('together-days')).toBeVisible()
  await expect(page.getByTestId('note-input')).toHaveCount(0)
  await expect(page.getByTestId('expense-add')).toHaveCount(0)
})

test('admin adds a note, an expense and a mood check-in', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.goto('/relationship')
  const text = `E2E Notiz ${Date.now()}`
  await page.getByTestId('note-input').fill(text)
  await page.getByTestId('note-add').click()
  await expect(page.getByTestId('relationship-notes')).toContainText(text)

  const balance = page.getByTestId('expense-balance')
  const before = await balance.textContent()
  await page.getByTestId('expense-add').click()
  await page.getByTestId('expense-title').locator('input').fill('E2E Kino')
  await page.getByTestId('expense-amount').locator('input').fill('30')
  await page.getByTestId('expense-save').click()
  await expect(page.getByTestId('relationship-expenses')).toContainText('E2E Kino')
  await expect(balance).not.toHaveText(before!)

  await page.getByTestId('mood-b-5').click()
  await expect(page.getByTestId('mood-b-5')).toHaveAttribute('aria-pressed', 'true')
  expect(errors).toEqual([])
})
