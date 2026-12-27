import { expect, test } from '@playwright/test'
import { E2E_ADMIN, E2E_VIEWER } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

test('home dashboard shows weather, calendar, todos and plants', async ({ page }) => {
  const errors = trackPageErrors(page)
  await login(page, E2E_VIEWER)
  await page.getByTestId('nav-home').click()
  await expect(page.getByTestId('home-provider')).toBeVisible()
  await expect(page.getByTestId('weather-temp')).toBeVisible()
  await expect(page.getByTestId('home-calendar').locator('.cal__chip').first()).toBeVisible()
  await expect(page.getByTestId('todo-open').locator('li').first()).toBeVisible()
  await expect(page.getByTestId('plant-grid').locator('.plant')).toHaveCount(5)
  // Viewer is read-only
  await expect(page.getByTestId('plant-add')).toHaveCount(0)
  await expect(page.getByTestId('todo-input')).toHaveCount(0)
  expect(errors).toEqual([])
})

test('calendar switches views and navigates', async ({ page }) => {
  await login(page, E2E_VIEWER)
  await page.goto('/home')
  const title = page.getByTestId('cal-title')
  const initial = await title.textContent()
  await page.getByTestId('cal-next').click()
  await expect(title).not.toHaveText(initial!)
  await page.getByTestId('cal-today').click()
  await expect(title).toHaveText(initial!)
  await page.getByTestId('home-calendar').getByRole('button', { name: /^(Week|Woche)$/ }).click()
  await expect(page.locator('.cal__week')).toBeVisible()
})

test('admin manages todos', async ({ page }) => {
  await login(page, E2E_ADMIN)
  await page.goto('/home')
  const summary = `E2E ${Date.now()}`
  await page.getByTestId('todo-input').locator('input').fill(summary)
  await page.getByTestId('todo-add').click()
  const row = page.getByTestId('todo-open').locator('li', { hasText: summary })
  await expect(row).toBeVisible()
  await row.locator('input[type="checkbox"]').click()
  await expect(row).toHaveCount(0)
  await page.reload()
  await page.getByRole('button', { name: /^(Completed|Erledigt)/ }).click()
  await expect(page.getByTestId('todo-done')).toContainText(summary)
})

test('admin adds and waters a plant', async ({ page }) => {
  await login(page, E2E_ADMIN)
  await page.goto('/home')
  await page.getByTestId('plant-add').click()
  await page.getByTestId('plant-name').locator('input').fill('Orchidee E2E')
  await page.getByTestId('plant-save').click()
  const card = page.locator('.plant', { hasText: 'Orchidee E2E' })
  await expect(card).toBeVisible()
  await expect(card.getByTestId('plant-health')).toHaveText(/Unknown|Unbekannt/)
  await card.getByTestId('plant-water').click()
  await expect(card.getByTestId('plant-health')).toHaveText(/Needs fertilizer|Dünger nötig/)
})
