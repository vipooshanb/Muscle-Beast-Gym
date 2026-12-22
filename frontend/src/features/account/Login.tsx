import { useState, type FormEvent } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { api, type Session } from '@/lib/api'
import { phoneOk } from '@/lib/format'
import { useApp } from '@/context/AppContext'
import { useSave } from '@/hooks/useSave'
import AccountLayout, { Field, focusFirst, type Errors } from './AccountLayout'

/** One login for everyone. The server says who it is, and their own portal opens. */
export default function Login() {
  const { me, base, site, enter } = useApp()
  const [errors, setErrors] = useState<Errors>({})
  const { busy, error, save } = useSave()
  if (me) return <Navigate to={base} replace />

  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const { login, password } = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>
    const found: Errors = {}
    if (!login.includes('@') && !phoneOk(login)) found.login = 'Enter your 10-digit phone number, or your staff email.'
    if (!password) found.password = 'Enter your password.'
    setErrors(found)
    if (!focusFirst(e.currentTarget, found)) return
    save(async () => enter(await api<Session>('/auth/login', { body: { login, password } })))
  }

  return (
    <AccountLayout title="Log in">
      <form onSubmit={submit} noValidate>
        <Field id="login" label="Phone number" hint="Staff: use your email." autoComplete="username" error={errors.login} />
        <Field id="password" label="Password" type="password" autoComplete="current-password" error={errors.password} />
        {error && <p className="bad" role="alert">{error}</p>}
        <button className="btn gold" disabled={busy}>Log in</button>
      </form>
      <p className="switch">New here? <Link to="/register">Register now</Link></p>
      {site?.phone && <p className="switch">Forgot your password? Call <a href={`tel:${site.phone.replace(/\s/g, '')}`}>{site.phone}</a></p>}
    </AccountLayout>
  )
}
