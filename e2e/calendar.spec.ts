import { expect, test } from '@playwright/test'
import { E2E_ADMIN, E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

const today = () => new Date().toLocaleDateString('sv-SE')

test('viewer sees the calendar read-only', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_VIEWER)
  await page.goto('/calendar')
  await expect(page.getByTestId('planner-title')).toBeVisible()
  await expect(page.getByTestId('repo-calendar')).toBeVisible()
  await expect(page.getByTestId('event-new')).toHaveCount(0)
  await expect(page.getByTestId('todo-quick-text')).toHaveCount(0)
  // Demo appointments are seeded into the empty repository
  await page.getByTestId('planner-view-agenda').click()
  await expect(page.getByTestId('planner-event').first()).toBeVisible()
  await page.getByTestId('planner-event').first().click()
  await expect(page.getByTestId('event-card')).toBeVisible()
  await expect(page.getByTestId('event-card-edit')).toHaveCount(0)
  expect(errors).toEqual([])
})

test('admin creates, edits and deletes an appointment and completes a task', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_ADMIN)
  await page.goto('/calendar')
  await page.getByTestId('planner-view-month').click()

  // Create
  const title = `E2E Termin ${Date.now()}`
  await page.getByTestId('event-new').click()
  await page.getByTestId('event-title').locator('input').fill(title)
  await page.getByTestId('event-start-date').locator('input').fill(today())
  await page.getByTestId('event-start-time').locator('input').fill('10:00')
  await page.getByTestId('event-end-date').locator('input').fill(today())
  await page.getByTestId('event-end-time').locator('input').fill('11:30')
  await page.getByTestId('event-location').locator('input').fill('Sitzungszimmer')
  await page.getByTestId('event-save').click()
  const chip = page.getByTestId('planner-event').filter({ hasText: title })
  await expect(chip).toBeVisible()

  // Views
  await page.getByTestId('planner-view-week').click()
  await expect(page.getByTestId('planner-event').filter({ hasText: title })).toBeVisible()
  await page.getByTestId('planner-view-day').click()
  await page.getByTestId('planner-today').click()
  await expect(page.getByTestId('planner-event').filter({ hasText: title })).toContainText('Sitzungszimmer')
  await page.getByTestId('planner-view-agenda').click()

  // Edit
  await page.getByTestId('planner-event').filter({ hasText: title }).click()
  await expect(page.getByTestId('event-card')).toContainText('Sitzungszimmer')
  await page.getByTestId('event-card-edit').click()
  await page.getByTestId('event-title').locator('input').fill(`${title} neu`)
  await page.getByTestId('event-save').click()
  await expect(page.getByTestId('planner-event').filter({ hasText: `${title} neu` })).toBeVisible()

  // Delete
  await page.getByTestId('planner-event').filter({ hasText: `${title} neu` }).click()
  await page.getByTestId('event-card-delete').click()
  await page.getByTestId('delete-confirm').click()
  await expect(page.getByTestId('planner-event').filter({ hasText: title })).toHaveCount(0)

  // Task due today: add, then tick off in the due list
  const task = `E2E Aufgabe ${Date.now()}`
  await page.getByTestId('todo-quick-due').locator('input').fill(today())
  await page.getByTestId('todo-quick-text').locator('input').fill(task)
  await page.getByTestId('todo-quick-add').click()
  const row = page.getByTestId('due-today').locator('.dtl__item').filter({ hasText: task })
  await expect(row).toBeVisible()
  await row.getByTestId('due-toggle').locator('input').click()
  await expect(page.getByTestId('due-today').locator('.dtl__item').filter({ hasText: task })).toHaveCount(0)
  expect(errors).toEqual([])
})

test('admin creates a weekly series and skips one occurrence', async ({ page }) => {
  await login(page, E2E_ADMIN)
  await page.goto('/calendar')
  await page.getByTestId('planner-view-agenda').click()
  await page.getByTestId('planner-today').click()

  const title = `E2E Serie ${Date.now()}`
  await page.getByTestId('event-new').click()
  await page.getByTestId('event-title').locator('input').fill(title)
  await page.getByTestId('event-start-date').locator('input').fill(today())
  await page.getByTestId('event-start-time').locator('input').fill('07:00')
  await page.getByTestId('event-end-time').locator('input').fill('07:30')
  await page.getByTestId('recurrence-freq').click()
  await page.getByRole('option', { name: 'wöchentlich' }).click()
  await expect(page.getByTestId('recurrence-summary')).toContainText('wöchentlich')
  await page.getByTestId('event-save').click()

  // 14 agenda days → two occurrences
  const items = page.getByTestId('planner-event').filter({ hasText: title })
  await expect(items).toHaveCount(2)
  await items.first().click()
  await expect(page.getByTestId('event-card')).toContainText('wöchentlich')
  await page.getByTestId('event-card-delete').click()
  await page.getByTestId('delete-one').click()
  await expect(items).toHaveCount(1)

  // Clean up the series
  await items.first().click()
  await page.getByTestId('event-card-delete').click()
  await page.getByTestId('delete-all').click()
  await expect(items).toHaveCount(0)
})
