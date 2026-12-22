export const rupees = (n: number) => `Rs ${n.toLocaleString('en-US')}`
export const length = (months: number) => (months === 1 ? '1 month' : `${months} months`)
export const people = (n: number) => (n === 1 ? 'One person' : n === 2 ? 'Couple' : `Group of ${n}`)
export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`
export const phoneOk = (v: string) => /^0\d{9}$/.test(v.replace(/\D/g, '').replace(/^94/, '0'))
export const showPhone = (p: string) => p.replace(/^(\d{3})(\d{3})(\d{4})$/, '$1 $2 $3')

const TZ = 'Asia/Colombo'
const asDate = (v: string) => (v.length === 10 ? new Date(`${v}T12:00:00+05:30`) : new Date(v))
export const day = (v: string) => asDate(v).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: TZ })
export const clock = (v: string) => asDate(v).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: TZ })
export const format = (v: string, o: Intl.DateTimeFormatOptions) => asDate(v).toLocaleDateString('en-GB', { ...o, timeZone: TZ })
export const todayIso = () => new Date().toLocaleDateString('en-CA', { timeZone: TZ })

/** Opens WhatsApp with a message ready to send. Nothing is sent until the person presses send. */
export const whatsapp = (phone: string, text: string) => `https://wa.me/94${phone.slice(1)}?text=${encodeURIComponent(text)}`
