import { expect, test } from '@playwright/test'
import { open, DESK, login, openMember, OWNER, person, register, takePayment } from './helpers'

// A real picture, so the browser can read it and make it smaller.
const photo = async (page: import('@playwright/test').Page) => Buffer.from(await page.evaluate(() => {
  const c = Object.assign(document.createElement('canvas'), { width: 2400, height: 1200 })
  const x = c.getContext('2d')!
  x.fillStyle = '#fff'; x.fillRect(0, 0, 2400, 1200)
  x.fillStyle = '#123'; x.font = '160px sans-serif'; x.fillText('Bank transfer', 200, 600)
  return c.toDataURL('image/png').split(',')[1]
}), 'base64')

test('paying by bank slip: rejected, sent again, approved, and the door opens', async ({ browser }) => {
  const member = await person(browser), desk = await person(browser)
  await register(member, 'Slip Person')
  await login(desk, DESK)
  await member.getByRole('link', { name: 'Pay', exact: true }).click()
  await expect(member.getByRole('heading', { name: /Rs [\d,]+ to pay/ })).toBeVisible()
  await expect(member.getByText('Account 0000 0000 0000')).toBeVisible()
  const send = async () => {
    await member.getByLabel('Photo or PDF of the slip').setInputFiles({ name: 'slip.png', mimeType: 'image/png', buffer: await photo(member) })
    await member.getByLabel('Note').fill('REF 778')
    await member.getByRole('button', { name: 'Send slip' }).click()
    await expect(member.getByText(/Your slip for Rs [\d,]+ is waiting/)).toBeVisible()
  }
  await member.getByLabel('Photo or PDF of the slip').setInputFiles({ name: 'x.jpg', mimeType: 'image/jpeg', buffer: Buffer.from('not a picture') })
  await expect(member.getByRole('alert')).toContainText('This photo cannot be read.')
  await send()

  const openSlip = async () => {
    await open(desk, '/payments?tab=slips')
    await desk.getByRole('button', { name: 'Open the slip of Slip Person' }).click()
  }
  await openSlip()
  const picture = desk.getByRole('img', { name: 'Bank slip sent by Slip Person' })
  await expect(picture).toBeVisible()
  expect(await picture.evaluate((i: HTMLImageElement) => i.naturalWidth)).toBe(1600)
  await expect(desk.getByText('REF 778')).toBeVisible()
  await desk.getByRole('button', { name: 'Reject' }).click()
  await desk.getByLabel('Reason').fill('The date is missing')
  await desk.getByRole('button', { name: 'Reject' }).click()
  await expect(desk.getByRole('button', { name: 'Open the slip of Slip Person' })).toHaveCount(0)

  await expect(member.getByText('Your last slip was not accepted: The date is missing')).toBeVisible({ timeout: 10_000 })
  await send()
  await openSlip()
  await desk.getByRole('button', { name: 'Approve payment' }).click()
  await expect(desk.getByRole('button', { name: 'Open the slip of Slip Person' })).toHaveCount(0)
  await expect(member.getByRole('heading', { name: 'Nothing to pay now' })).toBeVisible({ timeout: 10_000 })
  await member.getByRole('link', { name: 'My pass', exact: true }).click()
  await expect(member.getByRole('heading', { name: 'Show this at the door' })).toBeVisible()
  await open(desk, '/access')
  await desk.getByLabel('Let in by name').fill('Slip Person')
  await desk.locator('.picks button', { hasText: 'Slip Person' }).click()
  await expect(desk.getByRole('heading', { name: 'Come in, Slip Person' })).toBeVisible()
})

test('paying in two parts', async ({ browser }) => {
  const member = await person(browser), desk = await person(browser)
  await register(member, 'Parts Person')
  await login(desk, DESK)
  await open(desk, '/payments')
  await desk.getByLabel('Find', { exact: true }).fill('Parts Person')
  await desk.getByRole('row', { name: /Parts Person/ }).getByRole('button', { name: 'Take payment' }).click()
  await desk.getByLabel('Amount received').fill('1000')
  await desk.getByRole('dialog').getByRole('button', { name: 'Take payment' }).click()
  await expect(desk.getByText('Rs 1,000 received. The plan starts when the rest is paid.')).toBeVisible()
  await expect(member.getByRole('heading', { name: 'Pay at reception to start' })).toBeVisible()
  await takePayment(desk) // the form now shows what is left
  await expect(member.getByRole('heading', { name: 'Show this at the door' })).toBeVisible({ timeout: 10_000 })
  await desk.getByRole('button', { name: 'Close' }).click()
  await expect(desk.getByRole('row', { name: /Parts Person/ })).toContainText('Paid')
})

test('a member asks for another plan, and the gym approves', async ({ browser }) => {
  const member = await person(browser), desk = await person(browser)
  await register(member, 'Renewal Person')
  await login(desk, DESK)
  await openMember(desk, 'Renewal Person')
  await takePayment(desk)
  await member.getByRole('link', { name: 'Pay', exact: true }).click()
  await expect(member.getByRole('heading', { name: 'Nothing to pay now' })).toBeVisible({ timeout: 10_000 })
  await member.getByLabel('Plan').selectOption({ label: 'Platinum, 1 month, Rs 6,000' })
  await member.getByRole('button', { name: 'Ask the gym' }).click()
  await expect(member.getByText('You asked for Platinum, 1 month.')).toBeVisible()

  await open(desk, '')
  await desk.getByRole('button', { name: /Waiting for you/ }).click()
  await desk.getByRole('link', { name: /Renewal request/ }).click()
  const row = desk.getByRole('row', { name: /Renewal Person/ })
  await row.getByRole('button', { name: 'Approve' }).click()
  await expect(row).toHaveCount(0)
  await expect(member.getByRole('heading', { name: 'Rs 6,000 to pay' })).toBeVisible({ timeout: 10_000 })
})

test('a couple plan: one pays, both come in', async ({ browser }) => {
  const one = await person(browser), two = await person(browser), desk = await person(browser)
  await register(one, 'Couple One')
  await register(two, 'Couple Two')
  await login(desk, DESK)
  await openMember(desk, 'Couple One')
  await desk.locator('select[name=plan]').selectOption({ label: 'Couple Gold, 1 month, Rs 6,000' })
  await expect(desk.getByLabel('Amount received')).toHaveValue('6000')
  await takePayment(desk)
  await desk.getByLabel('Add someone').fill('Couple Two')
  await desk.locator('.picks button', { hasText: 'Couple Two' }).click()
  await expect(desk.getByText('Couple One now pays for Couple Two.')).toBeVisible()
  await expect(two.getByRole('heading', { name: 'Show this at the door' })).toBeVisible({ timeout: 10_000 })
  await expect(one.getByText('You also pay for')).toBeVisible({ timeout: 10_000 })
  await desk.getByRole('button', { name: 'Take out Couple Two' }).click()
  await expect(two.getByRole('heading', { name: 'Pay at reception to start' })).toBeVisible({ timeout: 10_000 })
})

test('owner: discount, Excel file, cancelled invoice', async ({ browser }) => {
  const member = await person(browser), owner = await person(browser)
  await register(member, 'Discount Person')
  await login(owner, OWNER)
  await open(owner, '/payments')
  await owner.getByLabel('Find', { exact: true }).fill('Discount Person')
  const row = owner.getByRole('row', { name: /Discount Person/ })
  await row.getByRole('button', { name: 'Edit' }).click()
  await owner.getByLabel('Amount in rupees').fill('1234')
  await owner.getByLabel('Note').fill('Student')
  await owner.getByRole('button', { name: 'Save changes' }).click()
  await expect(row).toContainText('Rs 1,234')

  const saved = owner.waitForEvent('download')
  await owner.getByRole('button', { name: 'Export to Excel' }).click()
  const file = await (await saved).createReadStream()
  let text = ''
  for await (const part of file) text += part
  expect(text.trim().split('\n')).toHaveLength(2)
  expect(text).toContain('Discount Person')

  await row.getByRole('button', { name: 'Edit' }).click()
  await owner.getByRole('button', { name: 'Cancel this invoice' }).click()
  await owner.getByLabel('Why?').fill('Registered by mistake')
  await owner.getByRole('button', { name: 'Cancel invoice' }).click()
  await expect(row).toContainText('Cancelled')
  await owner.getByLabel('Status').selectOption('overdue')
  await expect(row).toHaveCount(0)
  await owner.getByRole('button', { name: 'Clear filters' }).click()
  await expect(owner.locator('tbody tr')).toHaveCount(50)
})
