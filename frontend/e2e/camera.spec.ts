import { writeFileSync } from 'node:fs'
import { chromium, expect, test } from '@playwright/test'
import { open, DESK, login, openMember, person, qrOf, register, takePayment } from './helpers'

test('the camera reads the QR code on a member’s phone', async ({ browser }, info) => {
  const member = await person(browser), desk = await person(browser)
  await register(member, 'Camera Person')
  await login(desk, DESK)
  await openMember(desk, 'Camera Person')
  await takePayment(desk)
  const old = await qrOf(member)
  await member.reload()
  await expect(member.getByRole('heading', { name: 'Show this at the door' })).toBeVisible()
  expect(await qrOf(member)).toBe(old)

  // Film the QR code shown on the member's screen: one grey picture, as a video file Chrome can use as its camera.
  const W = 640, H = 480
  const grey = await member.evaluate(async ([W, H]) => {
    const img = new Image()
    img.src = 'data:image/svg+xml,' + encodeURIComponent(new XMLSerializer().serializeToString(document.querySelector('.code svg')!))
    await img.decode()
    const c = Object.assign(document.createElement('canvas'), { width: W, height: H }).getContext('2d')!
    c.fillStyle = '#ccc'
    c.fillRect(0, 0, W, H)
    c.fillStyle = '#fff'
    c.fillRect(160, 80, 320, 320)
    c.drawImage(img, 190, 110, 260, 260)
    return [...c.getImageData(0, 0, W, H).data.filter((_, i) => i % 4 === 0)]
  }, [W, H])
  const video = info.outputPath('phone.y4m')
  writeFileSync(video, Buffer.concat([
    Buffer.from(`YUV4MPEG2 W${W} H${H} F10:1 Ip A1:1 C420jpeg\nFRAME\n`), Buffer.from(grey), Buffer.alloc((W * H) / 2, 128),
  ]))

  const withCamera = await chromium.launch({ channel: 'chrome', args: [
    '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', `--use-file-for-fake-video-capture=${video}`] })
  try {
    const page = await withCamera.newPage({ baseURL: info.project.use.baseURL })
    await login(page, DESK)
    await open(page, '/access')
    await page.getByRole('button', { name: 'Start camera' }).click()
    await expect(page.getByRole('heading', { name: 'Come in, Camera Person' })).toBeVisible({ timeout: 15_000 })
    // Holding the phone still must count once, not again and again.
    await page.waitForTimeout(7000)
    await expect(page.getByRole('heading', { name: 'Come in, Camera Person' })).toBeVisible()
    await expect(page.getByRole('row', { name: /Camera Person/ })).toHaveCount(1)
    await page.getByRole('button', { name: 'Stop camera' }).click()
  } finally {
    await withCamera.close()
  }
})
