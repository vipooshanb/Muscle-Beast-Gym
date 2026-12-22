import type { FormEvent } from 'react'
import { useState } from 'react'
import { useSave } from '@/hooks/useSave'
import { api, type Session } from '@/lib/api'
import { useApp } from '@/context/AppContext'
import { Dialog, ErrorText, Field, formData } from './ui'

export default function ChangePassword({ onClose }: { onClose: () => void }) {
  const { enter } = useApp()
  const { busy, error, save } = useSave()
  const [done, setDone] = useState(false)
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const body = formData(e.currentTarget)
    save(async () => { enter(await api<Session>('/auth/password', { body })); setDone(true) })
  }
  return (
    <Dialog title="Change password" onClose={onClose}>
      {done ? <p role="status">Password changed. Other phones and computers are logged out.</p> : (
        <form className="form" onSubmit={submit}>
          <Field label="Current password"><input name="current" type="password" autoComplete="current-password" required autoFocus /></Field>
          <Field label="New password" hint="At least 8 characters."><input name="new" type="password" autoComplete="new-password" minLength={8} required /></Field>
          <ErrorText>{error}</ErrorText>
          <button className="btn main" disabled={busy}>Change password</button>
        </form>
      )}
    </Dialog>
  )
}
