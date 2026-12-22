import { readFileSync } from 'node:fs'
import { defineConfig } from '@playwright/test'

// scripts/e2e.sh runs parts of the tests side by side. Each part has its own number, and so its own ports and database.
const PART = Number(process.env.E2E_PART ?? 0)

// The whole system: Chrome, the website, the API and MySQL. It has its own database, emptied at every run.
const env = readFileSync('../backend/.env', 'utf8')
const DATABASE_URL = process.env.E2E_DATABASE_URL ?? env.match(/^DATABASE_URL=(.*)$/m)![1].replace('/gym_manage_musclebeast?', PART ? `/gym_manage_${PART}_e2e?` : '/gym_manage_e2e?')
const API = 8010 + PART, WEB = 5300 + PART
const build = PART ? '' : 'npx vite build --outDir .e2e-dist --emptyOutDir && ' // the script has already built it
const python = '.venv/bin/python -m'

export default defineConfig({
  testDir: 'e2e',
  fullyParallel: false,
  workers: 1, // one database
  retries: 0,
  reporter: [['list'], ['html', { open: 'never', outputFolder: PART ? `playwright-report/${PART}` : undefined }]],
  outputDir: PART ? `test-results/${PART}` : undefined,
  use: {
    baseURL: `http://localhost:${WEB}`,
    channel: 'chrome',
    viewport: { width: 1280, height: 850 },
    timezoneId: 'America/New_York', // dates must be Sri Lankan even when the computer is not
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  webServer: [
    {
      command: `${python} app.cli reset-test-database && ${python} app.cli seed && exec ${python} uvicorn app.main:app --port ${API}`,
      cwd: '../backend',
      url: `http://127.0.0.1:${API}/api/health`,
      env: { DATABASE_URL, ENVIRONMENT: 'test', SECRET_KEY: 'e2e-only-key', JWT_SECRET: 'e2e-only-jwt-key-with-enough-letters', CORS_ORIGINS: '', VAPID_PUBLIC_KEY: 'BEl62iUYgUivxIkv69yViEuiBIa-Ib9-SkvMeAtA3LFgDzkrxZJjSgSnfckjBJuBkr3qBUYIHBQFLXYp5Nksh8U', VAPID_PRIVATE_KEY: 'e2e-not-a-real-key', DEMO_DATA: 'true', REGISTRATIONS_PER_HOUR: '1000' },
      reuseExistingServer: false,
      timeout: 60_000,
    },
    { command: `${build}npx vite preview --outDir .e2e-dist --port ${WEB} --strictPort${PART ? " --bypass-lock" : ""}`, url: `http://localhost:${WEB}`, env: { API_URL: `http://127.0.0.1:${API}` }, reuseExistingServer: false },
  ],
})
