// Installing the app on a phone, and notifications. Both need HTTPS (or localhost).
import { useEffect, useState } from 'react'
import { api } from './api'

interface InstallPrompt extends Event { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> }
let prompt: InstallPrompt | null = null
const changed = new EventTarget()

/** Starts the service worker. Android shows its install offer only after this. */
export function startServiceWorker() {
  window.addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); prompt = e as InstallPrompt; changed.dispatchEvent(new Event('x')) })
  window.addEventListener('appinstalled', () => { prompt = null; changed.dispatchEvent(new Event('x')) })
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {})
}

const installed = () => matchMedia('(display-mode: standalone)').matches || (navigator as { standalone?: boolean }).standalone === true
const iPhone = () => /iPhone|iPad|iPod/.test(navigator.userAgent)

/** "button": the browser can install it with one tap. "ios": Safari needs Share, then Add to Home Screen. */
export function useInstall() {
  const look = () => (installed() ? 'installed' : prompt ? 'button' : iPhone() ? 'ios' : 'none')
  const [how, setHow] = useState(look)
  useEffect(() => {
    const again = () => setHow(look())
    changed.addEventListener('x', again)
    return () => changed.removeEventListener('x', again)
  }, [])
  const install = async () => {
    if (!prompt) return
    await prompt.prompt()
    await prompt.userChoice
    prompt = null
    setHow(look())
  }
  return { how, install }
}

type PushState = 'loading' | 'unsupported' | 'install-first' | 'off' | 'on' | 'blocked'
const supported = () => 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window
const registration = () => navigator.serviceWorker.getRegistration()

function bytes(key: string) {
  const raw = atob(key.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (key.length % 4)) % 4))
  return Uint8Array.from(raw, (c) => c.charCodeAt(0))
}

async function state(): Promise<PushState> {
  if (!supported()) return iPhone() && !installed() ? 'install-first' : 'unsupported'
  if (Notification.permission === 'denied') return 'blocked'
  const sub = await (await registration())?.pushManager.getSubscription()
  return sub && Notification.permission === 'granted' ? 'on' : 'off'
}

export function usePush() {
  const [now, setNow] = useState<PushState>('loading')
  const [error, setError] = useState('')
  useEffect(() => { state().then(setNow) }, [])
  async function turnOn() {
    setError('')
    try {
      const { public_key } = await api<{ public_key: string | null }>('/push/key')
      if (!public_key) throw new Error('This server does not send notifications yet.')
      if ((await Notification.requestPermission()) !== 'granted') { setNow(await state()); return }
      const reg = (await registration()) ?? (await navigator.serviceWorker.register('/sw.js'))
      await navigator.serviceWorker.ready
      const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: bytes(public_key) })
      await api('/push/subscribe', { body: sub.toJSON() })
      setNow('on')
    } catch (e) {
      setError((e as Error).message || 'Notifications could not be turned on.')
    }
  }
  async function turnOff() {
    await forgetThisPhone()
    setNow(await state())
  }
  const test = () => api('/push/test', { method: 'POST' }).catch((e: Error) => setError(e.message))
  return { now, error, turnOn, turnOff, test }
}

/** Before logging out: the next person on this phone must not get your messages. */
export async function forgetThisPhone() {
  if (!supported()) return
  const sub = await (await registration())?.pushManager.getSubscription()
  if (!sub) return
  await api('/push/unsubscribe', { body: { endpoint: sub.endpoint } }).catch(() => {})
  await sub.unsubscribe().catch(() => {})
}
