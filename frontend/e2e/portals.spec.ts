import { expect, test } from '@playwright/test'
import { DESK, login, MEMBER, open, OWNER, person, register } from './helpers'

test('the owner turns parts of the reception portal off and on', async ({ browser }) => {
  const owner = await person(browser), desk = await person(browser)
  await login(owner, OWNER)
  await login(desk, DESK)
  await open(owner, '/settings')
  const reception = owner.locator('.card', { hasText: 'Reception portal' })
  const menu = desk.getByRole('navigation', { name: 'Main' })
  await expect(menu.getByRole('link', { name: 'Reports & Analytics' })).toHaveCount(0) // off until the owner says so

  await reception.getByRole('switch', { name: 'Reports' }).click()
  await reception.getByRole('switch', { name: 'Payments', exact: true }).click()
  await reception.getByRole('switch', { name: 'Renewals and slips' }).click()
  await expect(reception.getByRole('switch', { name: 'Renewals and slips' })).toHaveAttribute('aria-checked', 'false')
  await expect(menu.getByRole('link', { name: 'Reports & Analytics' })).toBeVisible({ timeout: 12_000 }) // without logging in again
  await expect(menu.getByRole('link', { name: /^Payments/ })).toHaveCount(0)
  await open(desk, '/payments')
  await expect(desk).toHaveURL(/\/reception$/)
  await open(desk, '/members')
  await expect(desk.locator('tbody tr').first()).toBeVisible()
  await expect(desk.getByRole('button', { name: 'Take payment' })).toHaveCount(0)

  await owner.reload() // the choice was saved
  for (const [name, now] of [['Reports', 'true'], ['Payments', 'false'], ['Renewals and slips', 'false']]) {
    const button = reception.getByRole('switch', { name, exact: true })
    await expect(button).toHaveAttribute('aria-checked', now)
    await button.click()
  }
  await expect(menu.getByRole('link', { name: /^Payments/ })).toBeVisible({ timeout: 12_000 })
})

test('the owner turns parts of the member portal off and on', async ({ browser }) => {
  const owner = await person(browser), member = await person(browser)
  await login(owner, OWNER)
  await login(member, MEMBER)
  await expect(member.locator('.code')).toBeVisible()
  await open(owner, '/settings')
  const card = owner.locator('.card', { hasText: 'Member portal' })
  const names = ['QR pass', 'Meal plan', 'Help']
  for (const name of names) await card.getByRole('switch', { name }).click()
  await expect(member.locator('.code')).toHaveCount(0, { timeout: 10_000 })
  await expect(member.getByRole('heading', { name: 'You can come in' })).toBeVisible()
  await expect(member.getByRole('link', { name: 'Meals' })).toHaveCount(0)
  await expect(member.getByRole('link', { name: 'Help' })).toHaveCount(0)
  await member.goto('/member/meals')
  await expect(member).toHaveURL(/\/member$/)
  for (const name of names) await card.getByRole('switch', { name }).click()
  await expect(member.locator('.code')).toBeVisible({ timeout: 10_000 })
})

test('each portal opens only for its own people', async ({ page }) => {
  for (const path of ['/admin', '/reception', '/member', '/admin/settings']) {
    await page.goto(path)
    await expect(page).toHaveURL(/login/)
  }
  await login(page, DESK)
  await page.goto('/admin/settings')
  await expect(page).toHaveURL(/\/reception$/)
  await page.goto('/member')
  await expect(page).toHaveURL(/\/reception$/)
})

test('the login stays after a reload, is not kept in storage, and ends everywhere on logout', async ({ page, context }) => {
  await login(page, OWNER)
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Welcome back, Arjun.' })).toBeVisible()
  expect(await page.evaluate(() => JSON.stringify({ ...localStorage, ...sessionStorage, c: document.cookie }))).not.toContain('eyJ')
  const two = await context.newPage()
  await Promise.all([two.goto('/admin/members'), page.reload()]) // two tabs ask for a new token together
  await expect(two.locator('tbody tr').first()).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Welcome back, Arjun.' })).toBeVisible()
  await page.getByRole('button', { name: 'Your account' }).click()
  await page.getByRole('button', { name: 'Log out' }).click()
  await expect(page).toHaveURL(/login/)
  await expect(two).toHaveURL(/login/, { timeout: 12_000 }) // the other tab notices by itself
})

test('an old access token is replaced without the person noticing', async ({ page }) => {
  await login(page, OWNER)
  let refused = 0
  await page.route('**/api/v1/members?*', (route) => (refused++ ? route.continue() : route.fulfill({ status: 401, json: { detail: 'Log in to continue.' } })))
  await page.getByRole('link', { name: /^Members( \d+)?$/ }).click()
  await expect(page.locator('tbody tr').first()).toBeVisible()
  expect(refused).toBeGreaterThan(1)
})

test('branches show their own people', async ({ page }) => {
  await login(page, OWNER)
  await open(page, '/members')
  await page.locator('.top').getByLabel('Branch').selectOption('VIP, Kings Street')
  await expect(page.locator('tbody tr').first()).toContainText('VIP, Kings Street')
  expect(new Set(await page.locator('tbody tr td:nth-child(6)').allTextContents())).toEqual(new Set(['VIP, Kings Street']))
})

test('the door scanner uses the key from Settings', async ({ page, request }) => {
  await login(page, OWNER)
  await open(page, '/settings?tab=branches')
  await page.getByRole('row', { name: /VIP/ }).getByRole('button', { name: 'New door key' }).click()
  await page.getByRole('button', { name: 'Make a new key' }).click()
  const key = await page.locator('.secret code').textContent()
  const send = (k: string) => request.post('/api/v1/door/scan', { headers: { 'X-Device-Key': k }, data: { method: 'finger', code: '1' } })
  expect((await send('guess')).status()).toBe(401)
  expect(await (await send(key!)).json()).toEqual({ open: false, message: 'Not recognised', name: null })
})

test('wrong passwords are refused, then slowed down', async ({ page }) => {
  await page.goto('/login')
  const attempt = async () => {
    await page.getByLabel('Phone number').fill('nobody@gym.test')
    await page.getByLabel('Password').fill('wrong')
    await page.getByRole('button', { name: 'Log in' }).click()
  }
  await attempt()
  await expect(page.getByRole('alert')).toHaveText('Those login details do not match. Check both and try again.')
  for (let i = 0; i < 8; i++) { await attempt(); await expect(page.getByRole('button', { name: 'Log in' })).toBeEnabled() }
  await expect(page.getByRole('alert')).toHaveText('Too many tries. Wait 5 minutes, then try again.')
})

test('the website: menu, photos, plans and choosing one', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('response', (r) => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`) })
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Bodybuilding')
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Plans' }).click()
  await expect(page.getByRole('heading', { name: 'Pick your plan' })).toBeInViewport()
  await page.getByRole('link', { name: 'Choose Gold' }).click()
  await expect(page.getByLabel('Plan')).toHaveValue(/\d+/)
  await expect(page.getByLabel('Plan').locator('option:checked')).toContainText('Gold')
  await page.goto('/')
  for (const id of ['training', 'plans', 'results', 'find-us']) await page.locator(`#${id}`).scrollIntoViewIfNeeded()
  await page.locator('.join img').scrollIntoViewIfNeeded()
  await expect.poll(() => page.evaluate(() => [...document.images].filter((i) => i.offsetParent && i.loading !== 'lazy' && !i.naturalWidth).length)).toBe(0)
  expect(errors).toEqual([])
})

test('a visitor registers and later finds their portal from the website', async ({ page }) => {
  await register(page, 'Website Person')
  await page.goto('/')
  await page.getByRole('link', { name: 'My membership' }).click()
  await expect(page).toHaveURL(/\/member$/)
})
