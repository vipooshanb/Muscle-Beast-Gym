import { useRef, useState, type FormEvent } from 'react'
import { Fingerprint, MessageCircle } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { api } from '@/lib/api'
import { clock, day, length, people, plural, rupees, showPhone, whatsapp } from '@/lib/format'
import type { DoorEvent, MemberDetail, Payment, StaffPlan } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { useTodoChanged } from '@/hooks/useTodo'
import MemberPicker from '@/components/MemberPicker'
import { BillTag, Dialog, ErrorText, Field, formData, Person, StatusTag } from '@/components/ui'

const how = { cash: 'Cash', card: 'Card', bank: 'Bank transfer' }

export default function MemberPanel({ id, onClose, onChange }: { id: string; onClose: () => void; onChange: () => void }) {
  const { data: m, error: loadError, reload } = useLoad<MemberDetail>(`/members/${id}`)
  const plans = useLoad<StaffPlan[]>('/plans').data
  const { busy, error, save } = useSave()
  const [done, setDone] = useState('')
  const [newPassword, setNewPassword] = useState(false)
  const [editing, setEditing] = useState(false)
  const { me, site, base, can } = useApp()
  const go = useNavigate()
  const request = useRef(crypto.randomUUID()) // the same payment sent twice is charged once
  const changed = useTodoChanged()
  const after = (message: string) => { setDone(message); reload(); onChange(); changed() }
  const [planId, setPlanId] = useState<number | null>(null)
  const plan = plans?.find((p) => p.id === (planId ?? m?.bill?.plan_id ?? m?.plan_id))
  const toPay = m?.bill && plan?.id === m.bill.plan_id ? m.bill.left : plan?.price ?? 0

  function pay(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = formData(e.currentTarget)
    save(async () => {
      const p = await api<Payment>('/payments', { body: { member_id: m!.id, plan_id: Number(f.plan), method: f.method, amount: Number(f.amount), request_id: request.current } })
      request.current = crypto.randomUUID()
      setPlanId(null)
      after(p.period_end ? `${rupees(p.amount)} received. Paid until ${day(p.period_end)}. Their QR code has changed.` : `${rupees(p.amount)} received. The plan starts when the rest is paid.`)
    })
  }
  function edit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = formData(e.currentTarget)
    save(async () => {
      await api(`/members/${id}`, { method: 'PUT', body: { ...f, branch_id: Number(f.branch_id) } })
      setEditing(false)
      after('Details saved.')
    })
  }
  const act = (path: string, body: unknown, message: string, method = 'POST') => save(async () => { await api(`/members/${id}/${path}`, { method, body }); after(message) })

  return (
    <Dialog title={m?.name ?? 'Member'} kind="panel" onClose={onClose}>
      {!m ? <p className="quiet">{loadError || 'Loading'}</p> : <>
        <dl className="facts">
          <div><dt>Status</dt><dd><StatusTag status={m.status} /></dd></div>
          <div><dt>Paid until</dt><dd>{m.expires_on ? day(m.expires_on) : 'Not paid yet'}</dd></div>
          <div><dt>Phone</dt><dd>{showPhone(m.phone)}</dd></div>
          <div><dt>Plan</dt><dd>{m.plan}, {length(m.months)}{m.group_size > 1 && ` (${people(m.group_size).toLowerCase()})`}</dd></div>
          <div><dt>Branch</dt><dd>{m.branch}</dd></div>
          <div><dt>Joined</dt><dd>{day(m.created_at)}</dd></div>
        </dl>
        {editing ? (
          <form className="form" onSubmit={edit}>
            <Field label="Full name"><input name="name" defaultValue={m.name} required autoFocus /></Field>
            <Field label="Phone number"><input name="phone" type="tel" defaultValue={m.phone} required /></Field>
            <Field label="Branch"><select name="branch_id" defaultValue={m.branch_id}>{me!.branches.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select></Field>
            <div className="row"><button className="btn main" disabled={busy}>Save details</button><button type="button" className="btn" onClick={() => setEditing(false)}>Close</button></div>
          </form>
        ) : <div><button className="btn small" onClick={() => setEditing(true)}>Edit details</button></div>}
        {done && <p className="note" role="status">{done}</p>}
        <ErrorText>{error}</ErrorText>

        {m.payer ? (
          <section className="block">
            <h2>Who pays</h2>
            <p><button className="link" onClick={() => go(`${base}/members?member=${m.payer!.id}`)}>{m.payer.name}</button> pays for this member. Take the payment there.</p>
            <div><button className="btn" disabled={busy} onClick={() => act('group', undefined, `${m.name} now pays for themself.`, 'DELETE')}>Take out of the group</button></div>
          </section>
        ) : m.status !== 'blocked' && m.status !== 'rejected' && can('payments') && (
          <form className="form block" onSubmit={pay}>
            <h2>{m.status === 'pending' ? 'Take the first payment' : 'Take payment'}</h2>
            {m.bill && <div className="row"><span>Invoice {m.bill.number}, due {day(m.bill.due_on)}</span><BillTag status={m.bill.status} />{m.bill.paid > 0 && <span>{rupees(m.bill.paid)} of {rupees(m.bill.amount)} paid</span>}</div>}
            {plan && plans && <>
              <Field label="Plan">
                <select name="plan" value={plan.id} onChange={(e) => setPlanId(Number(e.target.value))}>{plans.filter((p) => p.active || p.id === plan.id).map((p) => <option key={p.id} value={p.id}>{p.name}, {length(p.months)}, {rupees(p.price)}</option>)}</select>
              </Field>
              <div className="two">
                <Field label="Amount received"><input key={`${plan.id}-${toPay}`} name="amount" type="number" min={toPay ? 1 : 0} max={toPay} defaultValue={toPay} required /></Field>
                <Field label="Paid by"><select name="method">{Object.entries(how).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></Field>
              </div>
              <p className="quiet">{rupees(toPay)} to pay. If they pay less now, the plan starts when the rest is paid.</p>
            </>}
            <div className="row">
              <button className="btn main" disabled={busy || !plan}>Take payment</button>
              {m.bill?.status === 'overdue' && <a className="btn" target="_blank" rel="noreferrer" title="Opens WhatsApp with a message ready" href={whatsapp(m.phone, `Hi ${m.name.split(' ')[0]}, ${rupees(m.bill.left)} for ${m.bill.plan} at ${site!.name} was due on ${day(m.bill.due_on)}. Please pay at reception to keep training.`)}><MessageCircle size={17} />Remind</a>}
            </div>
          </form>
        )}

        {(m.group_size > 1 || m.group.length > 0) && !m.payer && (
          <section className="block">
            <h2>Others on this plan</h2>
            {m.group.length ? <ul className="lines">{m.group.map((p) => <li key={p.id}><Person id={p.id} name={p.name} /><button className="btn small" disabled={busy} aria-label={`Take out ${p.name}`} onClick={() => save(async () => { await api(`/members/${p.id}/group`, { method: 'DELETE' }); after(`${p.name} now pays for themself.`) })}>Take out</button></li>)}</ul> : <p className="quiet">Nobody yet.</p>}
            {m.group.length + 1 < m.group_size && <MemberPicker label="Add someone" hint={`${plural(m.group_size - 1 - m.group.length, 'place')} free. Add them as a member first.`} busy={busy} onPick={(p) => act('group', { member_id: p.id }, `${m.name} now pays for ${p.name}.`)} />}
          </section>
        )}

        <section className="block">
          <h2>Workout and meals</h2>
          {m.programs.length ? <ul className="lines">{m.programs.map((p) => <li key={p.assignment_id}><span>{p.name}<br /><span className="quiet">{p.kind === 'workout' ? 'Workout plan' : 'Meal plan'}</span></span><span className="quiet">Active {plural(p.active_days, 'day')} of 7</span></li>)}</ul> : <p className="quiet">No plans given. Open Workout plans or Meal plans to give one.</p>}
        </section>

        <section className="block">
          <h2>Fingerprint</h2>
          {m.finger_no
            ? <p>Saved as number <b>{m.finger_no}</b> on the door reader.</p>
            : <><p className="quiet">Save their finger on the reader under the number you get here. Only the number is kept in this system. Ask the member first; the QR code also opens the door.</p>
              <div><button className="btn" disabled={busy} onClick={() => act('finger', undefined, 'Fingerprint number created. Save the finger on the reader now.')}><Fingerprint size={18} />Add fingerprint</button></div></>}
        </section>

        {can('payments') && <section className="block">
          <h2>Payments</h2>
          {m.payments.length ? <ul className="lines">{m.payments.map((p) => <li key={p.id}><span>{day(p.paid_at)}<br /><span className="quiet">{p.cancelled_by ? 'Cancelled: ' : p.period_end ? '' : 'Part of '}{p.plan}, {length(p.months)}, {how[p.method].toLowerCase()}</span></span><b className="num">{rupees(p.amount)}</b></li>)}</ul> : <p className="quiet">No payments yet.</p>}
        </section>}
        <section className="block">
          <h2>Last tries at the door</h2>
          {m.visits.length ? <ul className="lines">{m.visits.map((v: DoorEvent) => <li key={v.id}><span>{day(v.at)}, {clock(v.at)}</span><span className={v.granted ? 'quiet' : 'error'}>{!v.granted ? v.reason : v.direction === 'in' ? 'Came in' : 'Went out'}</span></li>)}</ul> : <p className="quiet">No visits yet.</p>}
        </section>
        <section className="block">
          <h2>Account</h2>
          {newPassword ? (
            <form className="form" onSubmit={(e) => { e.preventDefault(); act('password', { password: formData(e.currentTarget).password }, 'New password saved. Tell the member.'); setNewPassword(false) }}>
              <Field label="New portal password" hint="At least 8 characters."><input name="password" type="password" autoComplete="new-password" minLength={8} required autoFocus /></Field>
              <div><button className="btn main" disabled={busy}>Save password</button></div>
            </form>
          ) : (
            <div className="row">
              <button className="btn" onClick={() => setNewPassword(true)}>Set portal password</button>
              {m.status === 'blocked' && <button className="btn" disabled={busy} onClick={() => act('state', { action: 'unblock' }, 'Unblocked.')}>Unblock</button>}
              {m.status === 'pending' && <button className="btn risk" disabled={busy} onClick={() => act('state', { action: 'reject' }, 'Registration rejected.')}>Reject registration</button>}
              {['active', 'expiring', 'expired'].includes(m.status) && <button className="btn risk" disabled={busy} onClick={() => act('state', { action: 'block' }, 'Blocked. The door stays shut for them.')}>Block</button>}
            </div>
          )}
        </section>
      </>}
    </Dialog>
  )
}
