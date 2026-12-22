import { useState } from 'react'
import { useLoad } from '@/hooks/useLoad'
import { useTyped } from '@/hooks/useTyped'
import { showPhone } from '@/lib/format'
import type { Member, Page } from '@/types/api'
import { Field, StatusTag } from './ui'

interface Props { label: string; hint?: string; fingers?: boolean; busy: boolean; onPick: (m: Member) => void }

/** Find a member by name or phone, then press them. */
export default function MemberPicker({ label, hint, fingers = false, busy, onPick }: Props) {
  const [text, setText] = useState('')
  const q = useTyped(text.trim())
  return (
    <div className="form">
      <Field label={label} hint={hint}><input type="search" autoComplete="off" placeholder="Name or phone" value={text} onChange={(e) => setText(e.target.value)} /></Field>
      {q && text.trim() && <Found q={q} fingers={fingers} busy={busy} onPick={(m) => { setText(''); onPick(m) }} />}
    </div>
  )
}

function Found({ q, fingers, busy, onPick }: { q: string; fingers: boolean; busy: boolean; onPick: (m: Member) => void }) {
  const { data } = useLoad<Page<Member>>(`/members?size=6&q=${encodeURIComponent(q)}${fingers ? '&has_finger=true' : ''}`)
  if (!data) return null
  if (!data.items.length) return <p className="quiet">{fingers ? 'Nobody with a saved fingerprint matches.' : 'Nobody matches.'}</p>
  return (
    <ul className="picks">
      {data.items.map((m) => (
        <li key={m.id}><button type="button" disabled={busy} onClick={() => onPick(m)}><span><b>{m.name}</b> <span className="quiet">{showPhone(m.phone)}</span></span><StatusTag status={m.status} /></button></li>
      ))}
    </ul>
  )
}
