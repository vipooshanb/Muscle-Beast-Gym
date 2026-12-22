import { expect, type Browser, type Page } from '@playwright/test'

// The sample logins from backend/app/db/seed.py
export const PASSWORD = 'gym-demo-2026'
export const OWNER = 'owner@musclebeast.test'
export const DESK = 'reception@musclebeast.test'
export const MEMBER = '070 000 0001'

/** A separate person, with their own cookies. */
export async function person(browser: Browser) {
  return (await browser.newContext()).newPage()
}

export async function login(page: Page, name: string, password = PASSWORD) {
  await page.goto('/login')
  await page.getByLabel('Phone number').fill(name)
  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Log in' }).click()
  await expect(page).toHaveURL(/\/(admin|reception|member)$/)
}
/** Forgets the login in this browser, like after two weeks away. */
export async function forget(page: Page) {
  await page.context().clearCookies()
  await page.goto('/')
}

// Starts from the clock: after a failed test Playwright starts a new process, which would count from 0 again.
let next = Date.now() % 10_000_000
export async function register(page: Page, name: string) {
  const phone = `071${String(++next % 10_000_000).padStart(7, '0')}`
  await page.goto('/register')
  await page.getByLabel('Full name').fill(name)
  await page.getByLabel('Phone number').fill(phone)
  await page.getByLabel('Password').fill('member-pass-1')
  await page.getByRole('button', { name: 'Register now' }).click()
  await expect(page.getByRole('heading', { name: 'Pay at reception to start' })).toBeVisible()
  return phone
}

/** The code in the member's portal, which loads again every 5 seconds. */
export const qrOf = async (page: Page): Promise<string> => (await (await page.waitForResponse((r) => r.url().endsWith('/api/v1/portal') && r.ok())).json()).qr

/** What a USB scanner does: types the code and presses Enter. */
export async function scanQr(page: Page, code: string) {
  await page.getByLabel('Or use a USB scanner').fill(code)
  await page.getByLabel('Or use a USB scanner').press('Enter')
}

/** Opens a page of the portal this person is in: /admin or /reception. */
export const open = (page: Page, path: string) => page.goto(`/${new URL(page.url()).pathname.split('/')[1]}${path}`)

export async function openMember(page: Page, name: string) {
  await open(page, '/members')
  await page.getByLabel('Find in this list').fill(name)
  await page.getByRole('button', { name }).first().click()
  await expect(page.getByRole('dialog', { name })).toBeVisible()
}

export async function takePayment(page: Page) {
  await page.getByRole('dialog').getByRole('button', { name: 'Take payment' }).click()
  await expect(page.getByText('Their QR code has changed.')).toBeVisible()
}
