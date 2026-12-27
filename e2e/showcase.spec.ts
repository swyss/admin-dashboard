import { expect, test } from '@playwright/test'
import { E2E_ADMIN } from '../playwright.config'
import { login, trackPageErrors } from './helpers'

test.beforeEach(async ({ page }) => {
  await login(page, E2E_ADMIN)
})

test('props editor updates the custom component and snippet', async ({ page }) => {
  await page.goto('/showcase/custom/RadialGauge')
  await expect(page.getByTestId('showcase-title')).toHaveText('RadialGauge')
  const unit = page.getByLabel('unit')
  await unit.fill('bar')
  await expect(page.getByTestId('custom-demo-stage').locator('[role="meter"]')).toHaveAttribute('aria-valuetext', /bar$/)
  await expect(page.locator('pre code')).toContainText('unit="bar"')
})

test('search filters the navigation', async ({ page }) => {
  await page.goto('/showcase')
  await page.getByTestId('showcase-search').locator('input').fill('slider')
  const items = page.getByTestId('showcase-nav').locator('a[href*="/showcase/"]')
  await expect(items).toHaveCount(3) // CircularRangeSlider, VSlider, VRangeSlider
})

test('every showcase entry renders without uncaught errors', async ({ page }) => {
  test.setTimeout(720_000) // ~200 entries, one page load each
  const errors = trackPageErrors(page)
  await page.goto('/showcase')
  await expect(page.getByTestId('showcase-nav').locator('a[href*="/showcase/"]').first()).toBeVisible()
  const hrefs = await page
    .getByTestId('showcase-nav')
    .locator('a[href*="/showcase/"]')
    .evaluateAll((links) => links.map((a) => a.getAttribute('href')!))
  expect(hrefs.length).toBeGreaterThan(175)

  for (const href of hrefs) {
    await page.goto(href)
    const stage = page.locator('[data-testid="custom-demo-stage"], [data-testid="framework-demo-stage"]').first()
    await expect(stage, href).toBeVisible()
    await expect(stage.locator('.v-skeleton-loader').first(), href).toBeHidden({ timeout: 5000 }).catch(() => {})
    await expect(page.getByText(/Failed to load demo|Demo konnte nicht geladen werden/), href).toHaveCount(0)
  }
  expect(errors).toEqual([])
})
