import { useState, type FormEvent } from 'react'
import { Download } from 'lucide-react'
import { api } from '@/lib/api'
import { day, length, rupees } from '@/lib/format'
import type { Answer, Page, Renewal, Slip } from '@/types/api'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { useTodoChanged } from '@/hooks/useTodo'
import Pager from '@/components/Pager'
import { Dialog, ErrorText, Field, formData, Loading, Person } from '@/components/ui'

const SIZE = 50
const words: Record<Answer, [string, string]> = { waiting: ['Waiting', 'warn'], approved: ['Approved', 'good'], rejected: ['Rejected', 'bad'] }
export const AnswerTag = ({ status }: { status: Answer }) => <span className={`tag ${words[status][1]}`}>{words[status][0]}</span>

function useList<T>(path: string) {
  const [status, setStatus] = useState('waiting')
  const [page, setPage] = useState(1)
  const list = useLoad<Page<T>>(`${path}?status=${status}&page=${page}&size=${SIZE}`, 15000)
  const filter = (
    <div><select className="pick" aria-label="Show" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1) }}>
      <option value="waiting">Waiting for you</option><option value="approved">Approved</option><option value="rejected">Rejected</option><option value="all">All</option>
    </select></div>
  )
  const pager = list.data && <Pager page={page} size={SIZE} total={list.data.total} go={setPage} />
  return { ...list, filter, pager, waiting: status === 'waiting' }
}

function Reject({ who, path, onClose, onDone }: { who: string; path: string; onClose: () => void; onDone: () => void }) {
  const { busy, error, save } = useSave()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const { reason } = formData(e.currentTarget)
    save(async () => { await api(path, { body: { approve: false, reason } }); onDone() })
  }
  return (
    <Dialog title={`Reject ${who}?`} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Reason" hint="The member sees this in their portal."><input name="reason" required maxLength={200} autoFocus /></Field>
        <ErrorText>{error}</ErrorText>
        <div className="row"><button className="btn risk" disabled={busy}>Reject</button><button type="button" className="btn" onClick={onClose}>Go back</button></div>
      </form>
    </Dialog>
  )
}

export function Renewals() {
  const { data, error, reload, filter, pager, waiting } = useList<Renewal>('/renewals')
  const { busy, error: failed, save } = useSave()
  const changed = useTodoChanged()
  const [rejecting, setRejecting] = useState<Renewal | null>(null)
  const done = () => { setRejecting(null); reload(); changed() }
  return (
    <>
      {filter}
      <ErrorText>{failed}</ErrorText>
      {!data ? <Loading error={error} /> : (
        <section className="card scroll">
          {data.items.length ? (
            <table>
              <thead><tr><th>Member</th><th>Plan now</th><th>Ends</th><th>Wants</th><th className="right">Price</th><th>Asked</th><th>Answer</th></tr></thead>
              <tbody>{data.items.map((r) => (
                <tr key={r.id}>
                  <td><Person id={r.member_id} name={r.member} /></td><td>{r.now_plan}</td><td>{r.expires_on ? day(r.expires_on) : <span className="quiet">Not paid yet</span>}</td>
                  <td><b>{r.plan}, {length(r.months)}</b></td><td className="right">{rupees(r.price)}</td><td>{day(r.created_at)}</td>
                  <td>{r.status === 'waiting' ? <span className="actions">
                    <button className="btn small main" disabled={busy} onClick={() => save(async () => { await api(`/renewals/${r.id}/answer`, { body: { approve: true } }); done() })}>Approve</button>
                    <button className="btn small risk" onClick={() => setRejecting(r)}>Reject</button>
                  </span> : <><AnswerTag status={r.status} /> <span className="quiet">{r.reason || r.decided_by}</span></>}</td>
                </tr>
              ))}</tbody>
            </table>
          ) : <p className="empty">{waiting ? 'No requests waiting. Members ask to renew in their portal.' : 'Nothing here yet.'}</p>}
        </section>
      )}
      {pager}
      {rejecting && <Reject who={`${rejecting.member}’s request`} path={`/renewals/${rejecting.id}/answer`} onClose={() => setRejecting(null)} onDone={done} />}
    </>
  )
}

export function Slips() {
  const { data, error, reload, filter, pager, waiting } = useList<Slip>('/slips')
  const changed = useTodoChanged()
  const [open, setOpen] = useState<Slip | null>(null)
  return (
    <>
      {filter}
      {!data ? <Loading error={error} /> : (
        <section className="card scroll">
          {data.items.length ? (
            <table>
              <thead><tr><th>Member</th><th>For</th><th className="right">Amount</th><th>Sent</th><th>Status</th><th><span className="sr">Actions</span></th></tr></thead>
              <tbody>{data.items.map((s) => (
                <tr key={s.id}>
                  <td><Person id={s.member_id} name={s.member} /></td><td>Invoice {s.invoice_no}, {s.plan}</td><td className="right"><b>{rupees(s.amount)}</b></td><td>{day(s.created_at)}</td>
                  <td><AnswerTag status={s.status} /> <span className="quiet">{s.reason || s.decided_by}</span></td>
                  <td className="right"><button className="btn small" aria-label={`Open the slip of ${s.member}`} onClick={() => setOpen(s)}>Open slip</button></td>
                </tr>
              ))}</tbody>
            </table>
          ) : <p className="empty">{waiting ? 'No slips waiting. Members send a photo of their bank transfer from their portal.' : 'Nothing here yet.'}</p>}
        </section>
      )}
      {pager}
      {open && <SlipDialog s={open} onClose={() => setOpen(null)} onDone={() => { setOpen(null); reload(); changed() }} />}
    </>
  )
}

function SlipDialog({ s, onClose, onDone }: { s: Slip; onClose: () => void; onDone: () => void }) {
  const { data: file, error: loadError } = useLoad<{ type: string; data: string }>(`/slips/${s.id}/file`)
  const { busy, error, save } = useSave()
  const [rejecting, setRejecting] = useState(false)
  const path = `/slips/${s.id}/answer`
  function approve(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const { amount } = formData(e.currentTarget)
    save(async () => { await api(path, { body: { approve: true, amount: Number(amount) } }); onDone() })
  }
  if (rejecting) return <Reject who={`${s.member}’s slip`} path={path} onClose={() => setRejecting(false)} onDone={onDone} />
  const url = file && `data:${file.type};base64,${file.data}`
  return (
    <Dialog title={`Slip from ${s.member}`} onClose={onClose}>
      {!url ? <p className="quiet">{loadError || 'Loading'}</p>
        : file.type === 'application/pdf' ? <div><a className="btn" href={url} download={`slip-${s.id}.pdf`}><Download size={17} />Download the PDF</a></div>
          : <img className="slip" src={url} alt={`Bank slip sent by ${s.member}`} />}
      <dl className="facts">
        <div><dt>Invoice</dt><dd>{s.invoice_no}, {s.plan}</dd></div><div><dt>Left to pay</dt><dd>{rupees(s.left)}</dd></div>
        <div><dt>They wrote</dt><dd>{rupees(s.amount)}</dd></div><div><dt>Note</dt><dd>{s.note || 'None'}</dd></div>
      </dl>
      {s.status === 'waiting' ? (
        <form className="form block" onSubmit={approve}>
          <Field label="Amount in the bank" hint="Change it if the bank shows something else."><input name="amount" type="number" min={1} defaultValue={s.amount} required /></Field>
          <ErrorText>{error}</ErrorText>
          <div className="row"><button className="btn main" disabled={busy}>Approve payment</button><button type="button" className="btn risk" onClick={() => setRejecting(true)}>Reject</button></div>
        </form>
      ) : <p><AnswerTag status={s.status} /> <span className="quiet">{s.decided_by}{s.reason && `: ${s.reason}`}</span></p>}
    </Dialog>
  )
}
