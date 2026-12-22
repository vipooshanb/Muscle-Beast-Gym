import { useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { MessageCircle, Plus, Upload } from 'lucide-react'
import { api } from '@/lib/api'
import { day, length, rupees, showPhone, whatsapp } from '@/lib/format'
import type { Member, Page, StaffPlan, Status } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { Dialog, ErrorText, expiryText, Field, formData, Head, initials, Loading, StatusTag } from '@/components/ui'
import Pager from '@/components/Pager'
import { useTyped } from '@/hooks/useTyped'
import ImportMembers from './ImportMembers'
import MemberPanel from './MemberPanel'

const tabs: ['all' | Status, string][] = [
  ['all', 'All members'], ['pending', 'New registrations'], ['active', 'Active'], ['expiring', 'Expiring soon'], ['expired', 'Expired'], ['blocked', 'Blocked'],
]

const SIZE = 50

export default function Members() {
  const { me, site, can } = useApp()
  const [params, setParams] = useSearchParams()
  const status = params.get('status') ?? 'all'
  const open = params.get('member')
  const [text, setText] = useState('')
  const q = useTyped(text)
  const page = Number(params.get('page') ?? 1)
  const { data, error, reload } = useLoad<Page<Member>>(`/members?status=${status}&page=${page}&size=${SIZE}&q=${encodeURIComponent(q)}`)
  const set = (key: string, value: string | null) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key === 'status') next.delete('page')
    setParams(next, { replace: true })
  }

  return (
    <>
      <Head title="Members" text={data ? `${data.total} in this list` : undefined}>
        {me!.role === 'owner' && <button className="btn" onClick={() => set('import', '1')}><Upload size={17} />Import from Excel</button>}
        <button className="btn main" onClick={() => set('add', '1')}><Plus size={18} />Add member</button>
      </Head>
      <div className="page-head">
        <div className="tabs">
          {tabs.map(([key, label]) => <button key={key} aria-pressed={status === key} onClick={() => set('status', key === 'all' ? null : key)}>{label}</button>)}
        </div>
        <input className="pick" type="search" aria-label="Find in this list" placeholder="Name or phone" value={text} onChange={(e) => { setText(e.target.value); if (page > 1) set('page', null) }} />
      </div>
      {!data ? <Loading error={error} /> : (
        <section className="card scroll">
          {data.items.length ? (
            <table>
              <thead><tr><th>Member</th><th>Phone</th><th>Plan</th><th>Status</th><th>{status === 'pending' ? 'Registered' : 'Paid until'}</th><th>Branch</th><th><span className="sr">Actions</span></th></tr></thead>
              <tbody>
                {data.items.map((m) => (
                  <tr key={m.id}>
                    <td><button className="person" onClick={() => set('member', String(m.id))}><span className="face">{initials(m.name)}</span>{m.name}</button></td>
                    <td>{showPhone(m.phone)}</td>
                    <td>{m.plan}{m.months > 1 && `, ${length(m.months)}`}</td>
                    <td><StatusTag status={m.status} /></td>
                    <td>{status === 'pending' ? day(m.created_at) : m.expires_on ? <span title={expiryText(m)}>{day(m.expires_on)}</span> : <span className="quiet">Not paid</span>}</td>
                    <td>{m.branch}</td>
                    <td className="right">
                      {(m.status === 'expiring' || m.status === 'expired') && (
                        <a className="btn small" style={{ marginRight: '.5rem' }} target="_blank" rel="noreferrer" title="Opens WhatsApp with a message ready"
                          href={whatsapp(m.phone, `Hi ${m.name.split(' ')[0]}, your ${m.plan} plan at ${site!.name} ${m.status === 'expired' ? 'ended' : 'ends'} on ${day(m.expires_on!)}. Please pay at reception to keep training.`)}><MessageCircle size={16} />Remind</a>
                      )}
                      {m.status !== 'active' && m.status !== 'blocked' && can('payments') && <button className="btn small" onClick={() => set('member', String(m.id))}>Take payment</button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : <p className="empty">{q ? `Nobody here matches “${q}”.` : status === 'pending' ? 'No new registrations. They appear here when someone registers on the website.' : 'Nobody in this list.'}</p>}
        </section>
      )}
      {data && <Pager page={page} size={SIZE} total={data.total} go={(n) => set('page', n > 1 ? String(n) : null)} />}
      {params.has('import') && <ImportMembers onClose={() => set('import', null)} onDone={reload} />}
      {params.has('add') && <AddMember onClose={() => set('add', null)} onDone={(id) => { reload(); setParams({ member: String(id) }) }} />}
      {open && <MemberPanel key={open} id={open} onClose={() => set('member', null)} onChange={reload} />}
    </>
  )
}

function AddMember({ onClose, onDone }: { onClose: () => void; onDone: (id: number) => void }) {
  const { me, branch } = useApp()
  const plans = useLoad<StaffPlan[]>('/plans').data
  const { busy, error, save } = useSave()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = formData(e.currentTarget)
    save(async () => {
      const m = await api<Member>('/members', { body: { name: f.name, phone: f.phone, plan_id: Number(f.plan), branch_id: f.branch ? Number(f.branch) : null } })
      onDone(m.id)
    })
  }
  return (
    <Dialog title="Add member" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Full name"><input name="name" required autoFocus /></Field>
        <Field label="Phone number" hint="10 digits, like 077 123 4567."><input name="phone" type="tel" required /></Field>
        <Field label="Plan"><select name="plan">{plans?.filter((p) => p.active).map((p) => <option key={p.id} value={p.id}>{p.name}, {length(p.months)}, {rupees(p.price)}</option>)}</select></Field>
        {!branch && me!.branches.length > 1 && <Field label="Branch"><select name="branch">{me!.branches.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select></Field>}
        <ErrorText>{error}</ErrorText>
        <button className="btn main" disabled={busy || !plans}>Add member</button>
      </form>
    </Dialog>
  )
}
