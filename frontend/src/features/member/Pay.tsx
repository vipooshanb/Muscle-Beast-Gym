import { useState, type ChangeEvent, type FormEvent } from 'react'
import { api } from '@/lib/api'
import { day, length, people, rupees } from '@/lib/format'
import { readPicture } from '@/lib/picture'
import { useSave } from '@/hooks/useSave'
import { BillTag, ErrorText, Field, formData } from '@/components/ui'
import type { PortalData } from './MemberPortal'

/** What the member has to pay, sending a bank slip, and asking to renew. */
export default function Pay({ d, reload }: { d: PortalData; reload: () => void }) {
  const { bill, slip, renewal, member: m } = d
  const may = (feature: string) => d.features.includes(feature)
  const closed = m.status === 'blocked' || m.status === 'rejected'
  return (
    <>
      <section className="card pad form">
        <h1>{bill ? `${rupees(bill.left)} to pay` : 'Nothing to pay now'}</h1>
        {bill ? <>
          <div className="row"><BillTag status={bill.status} /><span>{bill.plan}, {length(bill.months)}</span></div>
          <p className="quiet">Invoice {bill.number}, {bill.status === 'overdue' ? 'was due' : 'due'} {day(bill.due_on)}.{bill.paid > 0 && ` ${rupees(bill.paid)} of ${rupees(bill.amount)} is paid.`}</p>
          <p>{may('renew') ? 'Pay at reception, or send the money to the gym’s bank account and a photo of the slip here.' : 'Pay at reception.'}</p>
        </> : <p className="quiet">{d.payer ? `${d.payer} pays for your plan.` : m.expires_on ? `Paid until ${day(m.expires_on)}.` : 'Ask reception about your plan.'}</p>}
      </section>

      {slip?.status === 'waiting' && <p className="note" role="status">Your slip for {rupees(slip.amount)} is waiting. The gym checks the bank first.</p>}
      {slip?.status === 'rejected' && bill && <p className="note" role="status">Your last slip was not accepted: {slip.reason}</p>}
      {may('renew') && bill && !closed && slip?.status !== 'waiting' && <SendSlip left={bill.left} bank={d.bank_details} reload={reload} />}

      {may('renew') && !d.payer && !closed && <Renew d={d} waiting={renewal?.status === 'waiting'} reload={reload} />}

      {may('payments') && <section className="card pad">
        <h2>Payments</h2>
        {d.payments.length ? <ul className="lines">{d.payments.map((p) => <li key={p.id}><span>{day(p.paid_at)}<br /><span className="quiet">{p.plan}, {p.period_end ? `until ${day(p.period_end)}` : 'part payment'}</span></span><b className="num">{rupees(p.amount)}</b></li>)}</ul> : <p className="quiet">No payments yet.</p>}
      </section>}
    </>
  )
}

function SendSlip({ left, bank, reload }: { left: number; bank: string; reload: () => void }) {
  const { busy, error, save, setError } = useSave()
  const [file, setFile] = useState<string | null>(null)
  async function choose(e: ChangeEvent<HTMLInputElement>) {
    setError('')
    setFile(null)
    const picked = e.target.files?.[0]
    if (!picked) return
    try { setFile(await readPicture(picked)) } catch (problem) { e.target.value = ''; setError((problem as Error).message) }
  }
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = formData(e.currentTarget)
    save(async () => { await api('/portal/slips', { body: { amount: Number(f.amount), note: f.note, file } }); reload() })
  }
  return (
    <section className="card pad">
      <form className="form" onSubmit={submit}>
        <h2>Send a bank slip</h2>
        {bank ? <p className="secret keep">{bank}</p> : <p className="quiet">Ask the gym for its bank account number.</p>}
        <Field label="Photo or PDF of the slip"><input type="file" accept="image/*,application/pdf" required onChange={choose} style={{ padding: '.5rem' }} /></Field>
        <Field label="Amount you sent"><input name="amount" type="number" min={1} max={left} defaultValue={left} required /></Field>
        <Field label="Note"><input name="note" maxLength={200} placeholder="Reference number" /></Field>
        <ErrorText>{error}</ErrorText>
        <button className="btn main" disabled={busy || !file}>Send slip</button>
      </form>
    </section>
  )
}

function Renew({ d, waiting, reload }: { d: PortalData; waiting: boolean; reload: () => void }) {
  const { busy, error, save } = useSave()
  const { renewal, member: m } = d
  if (waiting) return <p className="note" role="status">You asked for {renewal!.plan}, {length(renewal!.months)}. The gym will answer here.</p>
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const plan_id = Number(formData(e.currentTarget).plan)
    save(async () => { await api('/portal/renewals', { body: { plan_id } }); reload() })
  }
  return (
    <section className="card pad">
      <form className="form" onSubmit={submit}>
        <h2>{m.status === 'pending' ? 'Change your plan' : 'Renew or change your plan'}</h2>
        {renewal?.status === 'rejected' && <p className="quiet">Your last request was not accepted: {renewal.reason}</p>}
        {renewal?.status === 'approved' && d.bill && <p className="quiet">Your request for {renewal.plan} was approved.</p>}
        <Field label="Plan"><select name="plan" defaultValue={m.plan_id}>{d.plans.map((p) => <option key={p.id} value={p.id}>{p.name}, {length(p.months)}{p.people > 1 && ` (${people(p.people).toLowerCase()})`}, {rupees(p.price)}</option>)}</select></Field>
        <ErrorText>{error}</ErrorText>
        <button className="btn" disabled={busy}>Ask the gym</button>
      </form>
    </section>
  )
}
