import { expect, test } from '@playwright/test'
import { login, MEMBER, OWNER } from './helpers'

test('the app can be installed: manifest, icons and service worker', async ({ page, request }) => {
  await page.goto('/')
  const manifest = await (await request.get('/manifest.webmanifest')).json()
  expect(manifest).toMatchObject({ name: 'Muscle Beast Gym', display: 'standalone', start_url: '/login' })
  for (const icon of manifest.icons) expect((await request.get(icon.src)).headers()['content-type']).toBe('image/png')
  expect(await page.evaluate(async () => (await navigator.serviceWorker.ready).active?.scriptURL)).toMatch(/\/sw\.js$/)
})

test('a member turns notifications on, a push shows on the phone, and logging out turns them off', async ({ page, context }) => {
  await context.grantPermissions(['notifications'])
  // Chrome in a test has no connection to Google's push service, so the subscription itself is made up.
  await page.addInitScript(() => {
    let sub: object | null = null
    const made = { endpoint: 'https://push.example.test/e2e-phone', toJSON: () => ({ endpoint: made.endpoint, keys: { p256dh: 'p', auth: 'a' } }), unsubscribe: async () => { sub = null; return true } }
    PushManager.prototype.subscribe = async () => { sub = made; return made as unknown as PushSubscription }
    PushManager.prototype.getSubscription = async () => sub as PushSubscription | null
  })
  await login(page, MEMBER)
  const card = page.locator('.phone-card')
  const saved = page.waitForResponse((r) => r.url().endsWith('/api/v1/push/subscribe'))
  await card.getByRole('button', { name: 'Turn on' }).click()
  expect((await saved).status()).toBe(200)
  await expect(card.getByText('They are on for this phone.')).toBeVisible()

  // A real push message, delivered by Chrome to the service worker, which shows it.
  const cdp = await context.newCDPSession(page)
  const id = new Promise<string>((done) => cdp.on('ServiceWorker.workerRegistrationUpdated', ({ registrations }) => {
    const found = registrations.find((r: { scopeURL: string; isDeleted: boolean }) => !r.isDeleted && r.scopeURL.startsWith(new URL(page.url()).origin))
    if (found) done(found.registrationId)
  }))
  await cdp.send('ServiceWorker.enable')
  const origin = new URL(page.url()).origin
  await cdp.send('ServiceWorker.deliverPushMessage', { origin, registrationId: await id, data: JSON.stringify({ title: 'Payment received', body: 'Rs 4,500 for Gold.', url: '/member', tag: 'payment' }) })
  await expect.poll(() => page.evaluate(async () => (await (await navigator.serviceWorker.ready).getNotifications()).map((n) => `${n.title}: ${n.body}`))).toEqual(['Payment received: Rs 4,500 for Gold.'])

  const gone = page.waitForResponse((r) => r.url().endsWith('/api/v1/push/unsubscribe'))
  await page.getByRole('button', { name: 'Log out' }).click()
  expect((await gone).status()).toBe(200)
})

test('staff turn notifications on from their account menu', async ({ page, context }) => {
  await context.grantPermissions(['notifications'])
  await page.addInitScript(() => {
    const made = { endpoint: 'https://push.example.test/e2e-owner', toJSON: () => ({ endpoint: made.endpoint, keys: { p256dh: 'p', auth: 'a' } }), unsubscribe: async () => true }
    let sub: object | null = null
    PushManager.prototype.subscribe = async () => { sub = made; return made as unknown as PushSubscription }
    PushManager.prototype.getSubscription = async () => sub as PushSubscription | null
  })
  await login(page, OWNER)
  await page.getByRole('button', { name: 'Your account' }).click()
  const saved = page.waitForResponse((r) => r.url().endsWith('/api/v1/push/subscribe'))
  await page.getByRole('button', { name: 'Turn on notifications' }).click()
  expect((await saved).status()).toBe(200)
  await page.getByRole('button', { name: 'Your account' }).click()
  await expect(page.getByRole('button', { name: 'Turn off notifications' })).toBeVisible()
})
