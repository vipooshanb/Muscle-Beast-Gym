import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, keepSession, logOut, LOGGED_OUT, resume, scope, type Session } from '@/lib/api'
import { forgetThisPhone } from '@/lib/phone'
import type { Me, Site } from '@/types/api'

interface Value {
  me: Me | null // null for a visitor
  site: Site | null
  siteError: string
  /** The first part of every address in this person's portal: /admin, /reception or /member. */
  base: string
  branch: number | null // null = every branch
  /** The owner can do everything; others what the owner turned on in Settings. The server checks it too. */
  can: (...anyOf: string[]) => boolean
  chooseBranch: (id: number | null) => void
  enter: (session: Session) => void
  reloadMe: () => Promise<void>
  reloadSite: () => Promise<void>
  logout: () => Promise<void>
}
const Ctx = createContext<Value | null>(null)
export const useApp = () => useContext(Ctx)!

export const portalOf = (me: Me) => ({ owner: '/admin', reception: '/reception', member: '/member' })[me.role]
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)

export function AppProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null | undefined>()
  const [site, setSite] = useState<Site | null>(null)
  const [siteError, setSiteError] = useState('')
  const [picked, setPicked] = useState<number | null>(null)

  const reloadSite = useCallback(() => api<Site>('/site').then(setSite, (e: Error) => setSiteError(e.message)), [])
  const reloadMe = useCallback(async () => {
    const next = await api<Me>('/auth/me').catch(() => null)
    if (next) setMe((now) => (same(now, next) ? now : next))
  }, [])
  useEffect(() => { reloadSite(); resume().then(setMe) }, [reloadSite])
  useEffect(() => {
    const out = () => setMe(null)
    window.addEventListener(LOGGED_OUT, out)
    return () => window.removeEventListener(LOGGED_OUT, out)
  }, [])

  const branch = me ? me.fixed_branch ?? me.branches.find((b) => b.id === picked)?.id ?? null : null
  scope.branch = branch
  const value = useMemo((): Value => ({
    me: me ?? null, site, siteError, branch, reloadMe, reloadSite,
    base: me ? portalOf(me) : '',
    can: (...anyOf) => me?.role === 'owner' || anyOf.some((f) => me?.features.includes(f)),
    chooseBranch: setPicked,
    enter: (session) => setMe(keepSession(session)),
    logout: async () => { await Promise.race([forgetThisPhone(), new Promise((done) => setTimeout(done, 3000))]); await logOut(); setPicked(null); setMe(null) },
  }), [me, site, siteError, branch, reloadMe, reloadSite])

  if (me === undefined) return null // one moment, so the page does not flash the wrong state
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
