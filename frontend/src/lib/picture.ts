const MOST = 5_000_000

/** Base64 of a photo, made smaller so it sends quickly on mobile data, or of a PDF as it is. */
export async function readPicture(file: File): Promise<string> {
  let data: Blob = file
  if (file.type !== 'application/pdf') {
    const picture = await createImageBitmap(file).catch(() => null)
    if (!picture) throw new Error('This photo cannot be read. Send a JPG, a PNG or a PDF.')
    const scale = Math.min(1, 1600 / Math.max(picture.width, picture.height))
    const canvas = Object.assign(document.createElement('canvas'), { width: Math.ceil(picture.width * scale), height: Math.ceil(picture.height * scale) })
    const c = canvas.getContext('2d')!
    c.fillStyle = '#fff'
    c.fillRect(0, 0, canvas.width, canvas.height)
    c.drawImage(picture, 0, 0, canvas.width, canvas.height)
    data = await new Promise<Blob>((done) => canvas.toBlob((b) => done(b!), 'image/jpeg', 0.85))
  }
  if (data.size > MOST) throw new Error('This file is bigger than 5 MB. Send a photo instead.')
  return new Promise((done, fail) => {
    const reader = new FileReader()
    reader.onload = () => done(String(reader.result).split(',')[1])
    reader.onerror = () => fail(new Error('This file cannot be read. Choose it again.'))
    reader.readAsDataURL(data)
  })
}
