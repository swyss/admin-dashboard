import { expect, test } from '@playwright/test'
import { E2E_ADMIN, E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

test('viewer reads notes, tasks and ledger without edit controls', async ({ page }) => {
  await login(page, E2E_VIEWER)

  await page.goto('/notes')
  await expect(page.getByTestId('repo-notes')).toBeVisible()
  await expect(page.getByTestId('note-new')).toHaveCount(0)
  await expect(page.getByTestId('repo-sync-notes')).toHaveCount(0)

  await page.goto('/tasks')
  await expect(page.getByTestId('repo-tasks')).toBeVisible()
  await expect(page.getByTestId('list-new')).toHaveCount(0)
  await expect(page.getByTestId('task-input')).toHaveCount(0)

  await page.goto('/ledger')
  await expect(page.getByTestId('ledger-entries')).toBeVisible()
  await expect(page.getByTestId('ledger-add')).toHaveCount(0)
})

test('admin creates, edits and versions a note', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.goto('/notes')
  await expect(page.getByTestId('repo-state')).toBeVisible()

  const title = `E2E Notiz ${Date.now()}`
  await page.getByTestId('note-new').click()
  await page.getByTestId('note-new-title').locator('input').fill(title)
  await page.getByTestId('note-create').click()
  await expect(page.getByTestId('note-editor')).toBeVisible()

  const input = page.getByTestId('markdown-input')
  await input.fill(`# ${title}\n\nErste Fassung`)
  await expect(page.getByTestId('note-dirty')).toBeVisible()
  await page.getByTestId('note-save').click()
  await expect(page.getByTestId('note-dirty')).toHaveCount(0)

  await input.fill(`# ${title}\n\nZweite Fassung`)
  await page.getByTestId('note-save').click()
  await expect(page.getByTestId('note-dirty')).toHaveCount(0)

  // History: newest commit first, restoring an older version marks the draft dirty
  await page.getByTestId('note-history').click()
  await expect(page.getByTestId('commit-0')).toBeVisible()
  await expect(page.getByTestId('commit-1')).toBeVisible()
  await page.getByTestId('commit-1').click()
  await page.getByTestId('note-restore').click()
  await expect(input).toHaveValue(/Erste Fassung/)
  await expect(page.getByTestId('note-dirty')).toBeVisible()
  expect(errors).toEqual([])
})

test('admin creates a task list and completes a task', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.goto('/tasks')

  const title = `E2E Liste ${Date.now()}`
  await page.getByTestId('list-new').click()
  await page.getByTestId('list-title').locator('input').fill(title)
  await page.getByTestId('list-save').click()
  await expect(page.getByTestId('task-list')).toContainText(title)

  await page.getByTestId('task-input').fill('Testfall schreiben !hoch #e2e')
  await page.getByTestId('task-add').click()
  const row = page.locator('[data-testid^="task-"]', { hasText: 'Testfall schreiben' }).first()
  await expect(row).toContainText('#e2e')

  const toggle = row.locator('[data-testid^="task-toggle-"]')
  await toggle.click()
  await expect(toggle).toBeChecked()
  expect(errors).toEqual([])
})

test('admin books an expense and the balance changes', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.goto('/ledger')

  const balance = page.getByTestId('ledger-balance')
  await expect(balance).toBeVisible()
  const before = await balance.textContent()

  const description = `E2E Kino ${Date.now()}`
  await page.getByTestId('ledger-add').click()
  await page.getByTestId('ledger-description').locator('input').fill(description)
  await page.getByTestId('ledger-amount').locator('input').fill('27.50')
  await page.getByTestId('ledger-save').click()
  await expect(page.getByTestId('ledger-entries')).toContainText(description)
  await expect(balance).not.toHaveText(before!)

  // Month navigation: the previous month does not contain the new entry
  await page.getByTestId('month-prev').click()
  await expect(page.getByTestId('ledger-entries')).not.toContainText(description)
  expect(errors).toEqual([])
})
