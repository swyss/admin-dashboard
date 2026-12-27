import { expect, type Page } from '@playwright/test'

export async function login(page: Page, user: { username: string; password: string }): Promise<void> {
  await page.goto('/login')
  const username = page.getByTestId('login-username').locator('input')
  const password = page.getByTestId('login-password').locator('input')
  // Re-fill until the values stick: the form may still be mounting after navigation.
  await expect(async () => {
    await username.fill(user.username)
    await password.fill(user.password)
    await expect(username).toHaveValue(user.username, { timeout: 500 })
    await expect(password).toHaveValue(user.password, { timeout: 500 })
  }).toPass({ timeout: 10_000 })
  await page.getByTestId('login-submit').click()
  await expect(page).toHaveURL(/\/dashboard/)
}

/** Collects uncaught page errors so tests can assert a clean console. */
export function trackPageErrors(page: Page): string[] {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  return errors
}
