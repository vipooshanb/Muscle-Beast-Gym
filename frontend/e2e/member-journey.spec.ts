import { expect, test } from '@playwright/test'
import { open, DESK, login, openMember, person, qrOf, register, scanQr, takePayment } from './helpers'

test('a new person registers, pays and comes in with QR and finger', async ({ browser }) => {
  const member = await person(browser), desk = await person(browser)

  await member.goto('/')
  await member.getByRole('link', { name: 'Register now' }).first().click()
  await expect(member.getByRole('heading', { name: 'Register now' })).toBeVisible()
  await member.getByRole('button', { name: 'Register now' }).click()
  await expect(member.getByText('Enter your name.')).toBeVisible() // empty form
  await register(member, 'Journey Person')
  const firstQr = await qrOf(member)

  await login(desk, DESK)
  await open(desk, '/members?status=pending')
  await expect(desk.getByRole('button', { name: 'Journey Person' })).toBeVisible()

  await open(desk, '/access')
  await scanQr(desk, firstQr)
  await expect(desk.getByRole('heading', { name: 'Stop, Journey Person' })).toBeVisible()
  await expect(desk.getByText('Payment needed before the first visit.')).toBeVisible()
  await desk.getByRole('button', { name: 'Take payment' }).click()
  await takePayment(desk)
  await desk.getByRole('button', { name: 'Add fingerprint' }).click()
  await expect(desk.getByText(/Saved as number \d+/)).toBeVisible()

  // The member's phone updates by itself.
  await expect(member.getByRole('heading', { name: 'Show this at the door' })).toBeVisible({ timeout: 10_000 })
  const newQr = await qrOf(member)
  expect(newQr).not.toBe(firstQr)

  await open(desk, '/access')
  await scanQr(desk, firstQr)
  await expect(desk.getByText('Old QR code. Open the member portal for the new one.')).toBeVisible()
  await scanQr(desk, newQr)
  await expect(desk.getByRole('heading', { name: 'Come in, Journey Person' })).toBeVisible()
  await desk.getByLabel('Whose finger?').fill('Journey')
  await desk.locator('.picks button', { hasText: 'Journey Person' }).click()
  await expect(desk.getByRole('heading', { name: 'Stop, Journey Person' })).toBeVisible()
  await expect(desk.getByText('Already used in the last 5 minutes. See reception.')).toBeVisible()
  await desk.getByLabel('Let in by name').fill('Journey')
  await desk.locator('.picks button', { hasText: 'Journey Person' }).click()
  await expect(desk.getByRole('heading', { name: 'Come in, Journey Person' })).toBeVisible()

  await desk.getByRole('link', { name: 'Attendance' }).click()
  await expect(desk.getByRole('button', { name: 'Check out Journey Person' })).toHaveCount(1) // in the gym now
  await expect(desk.getByRole('row', { name: /Journey Person .* In / })).toHaveCount(2) // both visits
})

test('an expired member is stopped until they pay', async ({ page }) => {
  await login(page, DESK)
  await open(page, '/members?status=expired')
  const row = page.locator('tbody tr').first()
  const name = (await row.locator('button.person').textContent())!.slice(2)
  await expect(row.getByRole('link', { name: 'Remind' })).toHaveAttribute('href', /^https:\/\/wa\.me\/947\d{8}\?text=Hi/)

  await open(page, '/access')
  const pick = async () => {
    await page.getByLabel('Let in by name').fill(name)
    await page.locator('.picks button', { hasText: name }).click()
  }
  await pick()
  await expect(page.getByRole('heading', { name: `Stop, ${name}` })).toBeVisible()
  await expect(page.locator('.answer')).toContainText('Payment due. Plan ended')
  await openMember(page, name)
  await takePayment(page)
  await open(page, '/access')
  await pick()
  await expect(page.getByRole('heading', { name: `Come in, ${name}` })).toBeVisible()
})

test('reception sets a forgotten password, and the member logs in with it', async ({ browser }) => {
  const member = await person(browser), desk = await person(browser)
  const phone = await register(member, 'Forgetful Person')
  await login(desk, DESK)
  await openMember(desk, 'Forgetful Person')
  await desk.getByRole('button', { name: 'Set portal password' }).click()
  await desk.getByLabel('New portal password').fill('from-the-desk')
  await desk.getByRole('button', { name: 'Save password' }).click()
  await expect(desk.getByText('New password saved. Tell the member.')).toBeVisible()

  await expect(member).toHaveURL(/login/, { timeout: 10_000 }) // logged out by itself
  await login(member, phone, 'from-the-desk')
  await expect(member.getByText('Forgetful Person')).toBeVisible()
  await member.getByRole('button', { name: 'Change password' }).click()
  await member.getByLabel('Current password').fill('from-the-desk')
  await member.getByLabel('New password').fill('my-own-choice')
  await member.getByRole('dialog').getByRole('button', { name: 'Change password' }).click()
  await expect(member.getByText('Password changed.')).toBeVisible()
})
