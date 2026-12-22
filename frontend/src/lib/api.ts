import type { Me } from '@/types/api'

// The access token lives only in memory, so a script from elsewhere cannot find it in the browser's storage.
// It lasts 15 minutes. The refresh token is in a cookie that scripts cannot read; it fetches a new access token.
export interface Session { access_token: string; expires_in: number; me: Me }
export const LOGGED_OUT = 'mb:logged-out'

const FLAG = 'mb.logged-in' // only "somebody logged in here", so visitors do not ask for a token they cannot get
let token = ''
/** The branch chosen by the owner goes with every request. The server checks it. */
export const scope: { branch: number | null } = { branch: null }

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message) }
}

export function keepSession(session: Session): Me {
  token = session.access_token
  localStorage.setItem(FLAG, '1')
  return session.me
}
function forget() {
  token = ''
  localStorage.removeItem(FLAG)
}

interface Options { method?: string; body?: unknown }

function send(path: string, { method, body }: Options): Promise<Response> {
  const headers: Record<string, string> = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`
  if (scope.branch) headers['X-Branch-Id'] = String(scope.branch)
  return fetch(`/api/v1${path}`, {
    method: method ?? (body === undefined ? 'GET' : 'POST'), headers, body: body === undefined ? undefined : JSON.stringify(body),
  }).catch(() => { throw new ApiError('Cannot reach the server. Check your internet connection and try again.', 0) })
}

let refreshing: Promise<Me | null> | null = null
/** Gets a new access token. Many requests can ask at once, and many tabs; only one asks the server at a time. */
function refresh(): Promise<Me | null> {
  const ask = async () => {
    const res = await send('/auth/refresh', { method: 'POST' })
    if (res.ok) return keepSession(await res.json())
    if (res.status === 401) forget()
    return null
  }
  refreshing ??= (navigator.locks ? navigator.locks.request('mb.refresh', ask) : ask()).finally(() => { refreshing = null })
  return refreshing
}

/** Who is logged in when the page opens, or null for a visitor. */
export const resume = () => (localStorage.getItem(FLAG) ? refresh().catch(() => null) : Promise.resolve(null))

export async function logOut() {
  await send('/auth/logout', { method: 'POST' })
  forget()
}

export async function api<T>(path: string, options: Options = {}): Promise<T> {
  let res = await send(path, options)
  if (res.status === 401 && token && path !== '/auth/login') {
    if (await refresh()) res = await send(path, options)
    else window.dispatchEvent(new Event(LOGGED_OUT))
  }
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data?.detail
    throw new ApiError(
      typeof detail === 'string' ? detail
        : res.status === 422 ? 'Some details are missing or not valid. Check the form and try again.'
          : 'The server could not do this. Try again in a minute.',
      res.status,
    )
  }
  return data as T
}
