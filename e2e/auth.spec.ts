import { expect, test } from '@playwright/test'
import { E2E_ADMIN } from '../playwright.config'
import { login } from './helpers'

test('redirects unauthenticated users to login and back', async ({ page }) => {
  await page.goto('/showcase')
  await expect(page).toHaveURL(/\/login\?redirect=(%2F|\/)showcase$/)
  await page.getByTestId('login-username').locator('input').fill(E2E_ADMIN.username)
  await page.getByTestId('login-password').locator('input').fill(E2E_ADMIN.password)
  await page.getByTestId('login-submit').click()
  await expect(page).toHaveURL(/\/showcase$/)
})

test('shows an error for invalid credentials', async ({ page }) => {
  await page.goto('/login')
  await page.getByTestId('login-username').locator('input').fill('admin')
  await page.getByTestId('login-password').locator('input').fill('wrong-password')
  await page.getByTestId('login-submit').click()
  await expect(page.getByTestId('login-error')).toBeVisible()
})

test('logs out', async ({ page }) => {
  await login(page, E2E_ADMIN)
  await page.getByTestId('user-menu').click()
  await page.getByTestId('logout').click()
  await expect(page).toHaveURL(/\/login/)
  await page.goto('/dashboard')
  await expect(page).toHaveURL(/\/login/)
})
