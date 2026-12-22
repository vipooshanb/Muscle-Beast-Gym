import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'
import { forget, login, MEMBER, OWNER } from './helpers'

const pages = ['', '/members', '/members?member=1', '/members?add=1', '/plans', '/payments', '/attendance', '/access', '/workouts', '/meals', '/tickets', '/payments?tab=renewals', '/payments?tab=slips', '/payments?tab=receipts', '/attendance?tab=members', '/reports', '/expenses', '/staff', '/settings', '/settings?tab=gym', '/settings?tab=branches']
const mine = ['', '/pay', '/workout', '/meals', '/help']

async function settled(page: Page, path: string) {
  await page.goto(path)
  await page.waitForLoadState('networkidle')
}
async function check(page: Page, path: string) {
  await settled(page, path)
  await expect(page.locator('h1, h2').first()).toBeVisible()
  await scan(page, path)
}
async function scan(page: Page, path: string) {
  await page.waitForTimeout(300)
  const { violations, passes } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()
  expect(passes.length, `${path} was really checked`).toBeGreaterThan(10)
  expect(violations.map((v) => `${path} ${v.id}: ${v.nodes.map((n) => n.target).join(' | ')}`)).toEqual([])
}

test('accessibility: website and member portal', async ({ page }) => {
  test.slow()
  for (const path of ['/register', '/login', '/']) await check(page, path)
  for (const id of ['training', 'plans', 'results', 'find-us']) {
    await page.locator(`#${id}`).scrollIntoViewIfNeeded()
    await page.waitForTimeout(1300) // the headings rise into place first
    await scan(page, `website ${id}`)
  }
  await login(page, MEMBER)
  for (const path of mine) await check(page, `/member${path}`)
})

test('accessibility: windows that open', async ({ page }) => {
  test.slow()
  await login(page, OWNER)
  const open = async (path: string, name: string | RegExp) => {
    await settled(page, path)
    await page.getByRole('button', { name }).first().click()
    await expect(page.getByRole('dialog')).toBeVisible()
    await page.waitForLoadState('networkidle')
    await scan(page, `${path} ${name}`)
  }
  await open('/admin/workouts', 'Edit Beginner full body')
  await open('/admin/meals', 'Open Weight loss')
  await open('/admin/meals', 'Create plan')
  await open('/admin/staff', 'Open Ruwani Senanayake')
  await open('/admin/staff', 'Add staff')
  await open('/admin/payments?tab=slips', /Open the slip of/)
  await open('/admin/payments', 'Edit')
  await open('/admin/tickets', 'Changing my workout days')
  await open('/admin/tickets', 'New ticket')
  await open('/admin/settings?tab=branches', 'New door key')
})

test('accessibility: light portals', async ({ page }) => {
  test.slow()
  await login(page, OWNER)
  for (const path of pages) await check(page, `/admin${path}`)
})

test('dark theme: off at first, remembered, and readable for members', async ({ page }) => {
  test.slow()
  const theme = () => page.evaluate(() => document.documentElement.dataset.theme)
  await page.emulateMedia({ colorScheme: 'dark' }) // light stays the default even on a dark computer
  await login(page, MEMBER)
  await settled(page, '/member')
  expect(await theme()).toBe('light')
  await page.getByRole('button', { name: 'Change to dark theme' }).click()
  await page.reload()
  await expect(page.getByRole('button', { name: 'Change to light theme' })).toBeVisible()
  expect(await theme()).toBe('dark')
  for (const path of mine) await check(page, `/member${path}`)
  await forget(page)
  await login(page, OWNER)
  for (const [path, name] of [['/admin/payments', 'Edit'], ['/admin/meals', 'Edit Weight loss'], ['/admin/staff', 'Open Ruwani Senanayake'], ['/admin/tickets', 'Changing my workout days']]) {
    await settled(page, path)
    await page.getByRole('button', { name }).first().click()
    await page.waitForLoadState('networkidle')
    await scan(page, `dark ${path} ${name}`)
  }
  await settled(page, '/admin')
  await page.getByRole('button', { name: 'Change to light theme' }).click()
  expect(await theme()).toBe('light')
})

test('dark pages are readable', async ({ page }) => {
  test.slow()
  await page.addInitScript(() => localStorage.setItem('mb.theme', 'dark'))
  await login(page, OWNER)
  for (const path of pages) await check(page, `/admin${path}`)
})

test('nothing is wider than a phone', async ({ page }) => {
  test.slow()
  await page.setViewportSize({ width: 360, height: 740 })
  const fits = async (path: string) => {
    await settled(page, path)
    expect(await page.evaluate(() => document.documentElement.scrollWidth), path).toBe(360)
  }
  for (const path of ['/register', '/login', '/']) await fits(path)
  // The website hides what sticks out, so look at the menu itself, closed and open.
  const cut = () => page.locator('.nav a, .nav button').evaluateAll((all) => all.filter((e) => e.getClientRects().length && e.getBoundingClientRect().right > innerWidth).map((e) => e.textContent))
  await expect(page.getByRole('link', { name: 'Log in' })).toBeVisible()
  expect(await cut()).toEqual([])
  await page.getByRole('button', { name: 'Menu' }).click()
  await expect(page.locator('.nav').getByRole('link', { name: 'Register now' })).toBeVisible()
  expect(await cut()).toEqual([])
  await login(page, MEMBER)
  for (const path of mine) await fits(`/member${path}`)
  await forget(page)
  await login(page, OWNER)
  for (const path of pages) await fits(`/admin${path}`)
  await page.goto('/admin/meals')
  await page.getByRole('button', { name: 'Edit Weight loss' }).click()
  await expect(page.getByLabel('Plan name')).toBeVisible()
  const box = page.locator('dialog .dialog-body')
  expect(await box.evaluate((el) => el.scrollWidth - el.clientWidth)).toBe(0)
  await page.goto('/admin')
  await page.getByRole('button', { name: 'Open menu' }).click()
  await page.getByRole('link', { name: /^Payments/ }).first().click()
  await expect(page.getByRole('heading', { name: 'Payments', level: 1 })).toBeVisible()
})
