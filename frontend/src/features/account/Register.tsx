import { useState, type FormEvent } from 'react'
import { Link, Navigate, useSearchParams } from 'react-router-dom'
import { api, type Session } from '@/lib/api'
import { length, phoneOk, rupees } from '@/lib/format'
import { useApp } from '@/context/AppContext'
import { useSave } from '@/hooks/useSave'
import AccountLayout, { Field, focusFirst, type Errors } from './AccountLayout'

export default function Register() {
  const [params] = useSearchParams()
  const { me, base, site, siteError, enter } = useApp()
  const [errors, setErrors] = useState<Errors>({})
  const { busy, error, save } = useSave()
  if (me) return <Navigate to={base} replace />
  if (!site) return <AccountLayout title="Register now"><p>{siteError || 'Loading the plans'}</p></AccountLayout>
  const { plans, branches } = site

  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const data = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>
    const found: Errors = {}
    if (!data.name.trim()) found.name = 'Enter your name.'
    if (!phoneOk(data.phone)) found.phone = 'Enter a 10-digit number, like 077 123 4567.'
    if (data.password.length < 8) found.password = 'Use at least 8 characters.'
    setErrors(found)
    if (!focusFirst(e.currentTarget, found)) return
    const body = { name: data.name, phone: data.phone, password: data.password, plan_id: Number(data.plan), branch_id: Number(data.branch) }
    save(async () => enter(await api<Session>('/auth/register', { body })))
  }

  return (
    <AccountLayout title="Register now">
      <form onSubmit={submit} noValidate>
        <Field id="name" label="Full name" autoComplete="name" error={errors.name} />
        <Field id="phone" label="Phone number" type="tel" autoComplete="tel" hint="You’ll use this to log in." error={errors.phone} />
        <Field id="password" label="Password" type="password" autoComplete="new-password" hint="At least 8 characters." error={errors.password} />
        <div className="field">
          <label htmlFor="plan">Plan</label>
          <select id="plan" name="plan" defaultValue={plans.find((p) => String(p.id) === params.get('plan'))?.id}>
            {plans.map((p) => <option key={p.id} value={p.id}>{p.name}, {length(p.months)}{p.people > 1 && ` for ${p.people} people`}, {rupees(p.price)}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="branch">Branch</label>
          <select id="branch" name="branch">{branches.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select>
        </div>
        {error && <p className="bad" role="alert">{error}</p>}
        <button className="btn gold" disabled={busy}>Register now</button>
      </form>
      <p className="switch">Already a member? <Link to="/login">Log in</Link></p>
    </AccountLayout>
  )
}
