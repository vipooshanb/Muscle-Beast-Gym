import { useState, type FormEvent } from 'react'
import { CalendarCheck, CircleAlert, Download, FilePlus } from 'lucide-react'
import { api } from '@/lib/api'
import { download } from '@/lib/download'
import { day, format, length, plural, rupees, todayIso } from '@/lib/format'
import type { Invoice, Page } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { useTyped } from '@/hooks/useTyped'
import Pager from '@/components/Pager'
import { BillTag, Dialog, ErrorText, Field, formData, Loading, Person, Stats } from '@/components/ui'
import MemberPanel from './MemberPanel'

interface Totals { taken_today: number; payments_today: number; late: number; owed: number; new_today: number }
const SIZE = 50
const months = () => {
  const [y, m] = todayIso().split('-').map(Number)
  return Array.from({ length: 12 }, (_, i) => new Date(Date.UTC(y, m - 1 - i, 1)).toISOString().slice(0, 10))
}

export default function Invoices() {
  const owner = useApp().can('corrections')
  const none = { status: 'all', month: '', first: '', last: '' }
  const [text, setText] = useState('')
  const [filter, setFilter] = useState(none)
  const [page, setPage] = useState(1)
  const [paying, setPaying] = useState<number | null>(null)
  const [editing, setEditing] = useState<Invoice | null>(null)
  const { busy, error: failed, save } = useSave()
  const q = useTyped(text)
  const search = (find: string) => new URLSearchParams(Object.entries({ q: find, ...filter }).filter(([, v]) => v)).toString()
  const { data, error, reload } = useLoad<Page<Invoice>>(`/invoices?page=${page}&size=${SIZE}&${search(q)}`)
  const totals = useLoad<Totals>('/invoices/totals')
  const t = totals.data
  const change = (next: Partial<typeof none>) => { setFilter({ ...filter, ...next }); setPage(1) }
  const refresh = () => { reload(); totals.reload() }
  const filtered = text !== '' || JSON.stringify(filter) !== JSON.stringify(none)

  return (
    <>
      {t && <Stats items={[
        { label: 'Collected Today', value: rupees(t.taken_today), note: plural(t.payments_today, 'payment'), icon: CalendarCheck, tone: 'green' },
        { label: 'Overdue Invoices', value: t.late, note: `${rupees(t.owed)} not paid`, icon: CircleAlert, tone: 'red' },
        { label: 'New Invoices Today', value: t.new_today, note: 'Renewals and registrations', icon: FilePlus },
      ]} />}
      <div className="filters">
        <Field label="Find"><input type="search" placeholder="Member, plan or invoice number" value={text} onChange={(e) => { setText(e.target.value); setPage(1) }} /></Field>
        <Field label="Status"><select value={filter.status} onChange={(e) => change({ status: e.target.value })}>
          <option value="all">All</option><option value="open">Not paid</option><option value="due">To pay</option><option value="part">Part paid</option><option value="overdue">Overdue</option><option value="paid">Paid</option><option value="cancelled">Cancelled</option>
        </select></Field>
        <Field label="Month"><select value={filter.month} onChange={(e) => change({ month: e.target.value, first: '', last: '' })}>
          <option value="">Any month</option>{months().map((m) => <option key={m} value={m}>{format(m, { month: 'long', year: 'numeric' })}</option>)}
        </select></Field>
        <Field label="Made from"><input type="date" value={filter.first} max={todayIso()} onChange={(e) => change({ first: e.target.value, month: '' })} /></Field>
        <Field label="Made until"><input type="date" value={filter.last} onChange={(e) => change({ last: e.target.value, month: '' })} /></Field>
        <div className="row">
          <button className="btn" disabled={busy} onClick={() => save(async () => download(`invoices-${todayIso()}.csv`, await api<string>(`/invoices/export?${search(text)}`)))}><Download size={17} />Export to Excel</button>
          {filtered && <button className="link" onClick={() => { setText(''); setFilter(none); setPage(1) }}>Clear filters</button>}
        </div>
      </div>
      <ErrorText>{failed}</ErrorText>
      {!data ? <Loading error={error} /> : (
        <section className="card scroll">
          {data.items.length ? (
            <table>
              <thead><tr><th>Member</th><th>Plan and invoice</th><th className="right">Amount</th><th>Status</th><th>Due</th><th><span className="sr">Actions</span></th></tr></thead>
              <tbody>{data.items.map((i) => (
                <tr key={i.id}>
                  <td><Person id={i.member_id} name={i.member} /></td><td>{i.plan}, {length(i.months)}<br /><span className="quiet" title={`Made ${day(i.created_at)}`}>Invoice {i.number}</span></td>
                  <td className="right"><b>{rupees(i.amount)}</b>{i.paid > 0 && i.left > 0 && <><br /><span className="quiet">{rupees(i.left)} left</span></>}</td>
                  <td><BillTag status={i.status} />{i.days_late > 0 && <><br /><span className="quiet">{plural(i.days_late, 'day')} late</span></>}</td><td>{day(i.due_on)}</td>
                  <td className="right">{['due', 'part', 'overdue'].includes(i.status) && <span className="actions">
                    <button className="btn small" onClick={() => setPaying(i.member_id)}>Take payment</button>
                    {owner && <button className="btn small" onClick={() => setEditing(i)}>Edit</button>}
                  </span>}</td>
                </tr>
              ))}</tbody>
            </table>
          ) : <p className="empty">{filtered ? 'No invoices match.' : 'No invoices yet. The first one comes with the first registration.'}</p>}
        </section>
      )}
      {data && <Pager page={page} size={SIZE} total={data.total} go={setPage} />}
      {paying && <MemberPanel key={paying} id={String(paying)} onClose={() => setPaying(null)} onChange={refresh} />}
      {editing && <EditInvoice i={editing} onClose={() => setEditing(null)} onDone={() => { setEditing(null); refresh() }} />}
    </>
  )
}

function EditInvoice({ i, onClose, onDone }: { i: Invoice; onClose: () => void; onDone: () => void }) {
  const { busy, error, save, setError } = useSave()
  const [cancelling, setCancelling] = useState(false)
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = formData(e.currentTarget)
    save(async () => {
      if (cancelling) await api(`/invoices/${i.id}/cancel`, { body: f })
      else await api(`/invoices/${i.id}`, { method: 'PUT', body: { ...f, amount: Number(f.amount) } })
      onDone()
    })
  }
  return (
    <Dialog title={`Invoice ${i.number}, ${i.member}`} onClose={onClose}>
      {cancelling ? (
        <form key="cancel" className="form" onSubmit={submit}>
          <p>Use this when someone has left, or the invoice is wrong. They are not billed again until they come back.</p>
          <Field label="Why?"><input name="reason" required maxLength={200} autoFocus /></Field>
          <ErrorText>{error}</ErrorText>
          <div className="row"><button className="btn risk" disabled={busy}>Cancel invoice</button><button type="button" className="btn" onClick={() => setCancelling(false)}>Keep invoice</button></div>
        </form>
      ) : (
        <form key="edit" className="form" onSubmit={submit}>
          <p className="quiet">{i.plan}, {length(i.months)}. This changes only this invoice, for example for a discount.</p>
          <div className="two">
            <Field label="Amount in rupees"><input name="amount" type="number" min={0} defaultValue={i.amount} required autoFocus /></Field>
            <Field label="Due"><input name="due_on" type="date" defaultValue={i.due_on} required /></Field>
          </div>
          <Field label="Note"><input name="note" defaultValue={i.note} maxLength={200} /></Field>
          <ErrorText>{error}</ErrorText>
          <div className="row"><button className="btn main" disabled={busy}>Save changes</button><button type="button" className="btn risk" onClick={() => { setError(''); setCancelling(true) }}>Cancel this invoice</button></div>
        </form>
      )}
    </Dialog>
  )
}
