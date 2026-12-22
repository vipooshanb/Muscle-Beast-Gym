// The service worker: makes the app open fast from the home screen, and shows notifications.
// It never keeps answers from the API, so nobody sees another person's data or old prices.
const CACHE = 'mb-v1'

self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', (e) => e.waitUntil(
  caches.keys().then((names) => Promise.all(names.filter((n) => n !== CACHE).map((n) => caches.delete(n)))).then(() => self.clients.claim()),
))

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url)
  if (e.request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return
  if (url.pathname.startsWith('/assets/') || url.pathname.startsWith('/icons/')) {
    // These names change with every new version, so a saved copy is always right.
    e.respondWith(caches.match(e.request).then((saved) => saved || fetch(e.request).then((res) => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(e.request, copy)) }
      return res
    })))
  } else if (e.request.mode === 'navigate') {
    // The newest page when online; the last one seen when the phone has no signal.
    e.respondWith(fetch(e.request).then((res) => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put('/', copy)) }
      return res
    }).catch(() => caches.match('/')))
  }
})

self.addEventListener('push', (e) => {
  const m = e.data ? e.data.json() : { title: 'Muscle Beast Gym', body: '' }
  e.waitUntil(self.registration.showNotification(m.title, {
    body: m.body, icon: '/icons/icon-192.png', badge: '/icons/badge-96.png', tag: m.tag || undefined, renotify: !!m.tag, data: { url: m.url || '/' },
  }))
})

self.addEventListener('notificationclick', (e) => {
  e.notification.close()
  const url = new URL(e.notification.data.url, location.origin).href
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((open) => {
    const app = open.find((c) => c.url.startsWith(location.origin))
    return app ? app.focus().then((c) => c.navigate(url)) : self.clients.openWindow(url)
  }))
})
