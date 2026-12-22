import { hours } from './content'

const clock = (m: number) => {
  const h = Math.floor(m / 60)
  return `${h % 12 || 12}.${String(m % 60).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`
}

// Sri Lanka is UTC+5:30 all year, so shift and read the UTC fields.
export function openStatus(now = new Date()) {
  const local = new Date(now.getTime() + 330 * 60000)
  const day = local.getUTCDay()
  const mins = local.getUTCHours() * 60 + local.getUTCMinutes()
  const today = hours[day]
  if (mins < today.open) return { open: false, text: `Opens today at ${clock(today.open)}` }
  if (mins < today.close) return { open: true, text: `Open now until ${clock(today.close)}` }
  return { open: false, text: `Opens tomorrow at ${clock(hours[(day + 1) % 7].open)}` }
}
