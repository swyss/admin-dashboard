import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { defineConfig, devices } from '@playwright/test'

// E2E credentials are only used for the locally started test backend.
export const E2E_ADMIN = { username: 'admin', password: process.env.E2E_ADMIN_PASSWORD ?? 'e2e-admin-password' }
export const E2E_VIEWER = { username: 'viewer', password: process.env.E2E_VIEWER_PASSWORD ?? 'e2e-viewer-password' }

function testEnv(name: string): string {
  const value = process.env[name]
  if (!value) throw new Error(`${name} is not set. Run the E2E tests with: python admin.py test e2e`)
  return value
}

// Git-backed apps write to a throw-away directory, never to data/repos.
// Stored in the environment so that worker processes reuse the same directory.
process.env.E2E_GIT_REPOS_DIR ??= mkdtempSync(join(tmpdir(), 'ma-e2e-repos-'))

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 2 : 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: 'http://127.0.0.1:5173',
    trace: 'retain-on-failure',
    locale: 'de-CH', // assertions use the German texts
    screenshot: 'only-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: {
        ...devices['Desktop Chrome'],
        viewport: { width: 1440, height: 900 },
        // Optional: use an installed Chrome instead of the Playwright download
        launchOptions: process.env.PW_EXECUTABLE_PATH ? { executablePath: process.env.PW_EXECUTABLE_PATH } : {},
      },
    },
  ],
  // Backend (Python) and frontend (Vite) run in the foreground for the test run.
  // Run via `python admin.py test e2e`: it starts the data store containers, resets the
  // dedicated test databases and provides TEST_* (never the application data).
  webServer: [
    {
      // ADMIN_PYTHON: interpreter of the project environment, set by `python admin.py test e2e`
      command: `"${testEnv('ADMIN_PYTHON')}" -m app --mode none`,
      url: 'http://127.0.0.1:8000/health',
      timeout: 120_000,
      reuseExistingServer: false, // never test against a running application
      env: {
        APP_ENV: 'test',
        PORT: '8000',
        LOG_LEVEL: 'warning',
        ADMIN_PASSWORD: E2E_ADMIN.password,
        VIEWER_PASSWORD: E2E_VIEWER.password,
        LOGIN_RATE_LIMIT_PER_MINUTE: '100',
        // Test databases in the Docker containers, demo home data
        DATABASE_URL: testEnv('TEST_DATABASE_URL'),
        REDIS_URL: testEnv('TEST_REDIS_URL'),
        INFLUX_URL: testEnv('TEST_INFLUX_URL'),
        INFLUX_TOKEN: testEnv('TEST_INFLUX_TOKEN'),
        INFLUX_ORG: testEnv('TEST_INFLUX_ORG'),
        INFLUX_BUCKET: testEnv('TEST_INFLUX_BUCKET'),
        HA_URL: '',
        HA_TOKEN: '',
        // Deterministic probe target (the backend itself); weather providers are optional
        NETWORK_TARGETS: 'Backend=127.0.0.1:8000',
        NETWORK_PROBE_INTERVAL_SECONDS: '5',
        WEATHER_TIMEOUT_SECONDS: '5',
        // Local-only repositories (no remote) in a temporary directory
        GIT_REPOS_DIR: process.env.E2E_GIT_REPOS_DIR,
        NOTES_REPO_URL: '',
        TASKS_REPO_URL: '',
        LEDGER_REPO_URL: '',
        CALENDAR_REPO_URL: '',
        // Settings page: encrypted tokens; fast process simulation
        SETTINGS_SECRET_KEY: 'e2e-settings-secret-key-0123456789abcdef',
        PROCESS_TIME_FACTOR: '20',
        SMARTHOME_DEMO_ENABLED: 'true',
      },
    },
    {
      command: 'pnpm --filter @app/shell exec vite --host 127.0.0.1 --port 5173 --strictPort',
      url: 'http://127.0.0.1:5173',
      timeout: 120_000,
      reuseExistingServer: false, // never test against a running application
      env: { BACKEND_URL: 'http://127.0.0.1:8000' },
    },
  ],
})
