import { useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Printer, Receipt } from 'lucide-react'
import { clock, day, length, rupees } from '@/lib/format'
import type { Page, Payment } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import Pager from '@/components/Pager'
import { Dialog, ErrorText, Field, formData, Head, Loading, Person, Tabs } from '@/components/ui'
import { useSave } from '@/hooks/useSave'
import { useTyped } from '@/hooks/useTyped'
import { useTodo } from '@/hooks/useTodo'
import { api } from '@/lib/api'
import Invoices from './Invoices'
import { Renewals, Slips } from './Requests'

const how = { cash: 'Cash', card: 'Card', bank: 'Bank transfer' }

export function PaymentTable({ rows, compact = false, onChange }: { rows: Payment[]; compact?: boolean; onChange?: () => void }) {
  const [receipt, setReceipt] = useState<Payment | null>(null)
  if (!rows.length) return <p className="empty">No payments yet.</p>
  return (
    <div className="scroll">
      <table>
        <thead><tr><th>Member</th>{!compact && <th>Plan</th>}<th className="right">Amount</th><th>Method</th><th>Status</th>{!compact && <th>Date</th>}<th><span className="sr">Receipt</span></th></tr></thead>
        <tbody>
          {rows.map((p) => (
            <tr key={p.id} className={p.cancelled_by ? 'gone' : undefined}>
              <td><Person id={p.member_id} name={p.member} /></td>{!compact && <td>{p.plan}, {length(p.months)}</td>}
              <td className="right"><b>{rupees(p.amount)}</b></td><td>{how[p.method]}</td>
              <td><span className={`tag ${p.cancelled_by ? '' : p.period_end ? 'good' : 'warn'}`}>{p.cancelled_by ? 'Cancelled' : p.period_end ? 'Paid' : 'Part paid'}</span></td>{!compact && <td>{day(p.paid_at)}</td>}
              <td className="right"><button className="icon-btn inline" aria-label={`Receipt for ${p.member}`} onClick={() => setReceipt(p)}><Receipt size={17} /></button></td>
            </tr>
          ))}
        </tbody>
      </table>
      {receipt && <ReceiptDialog p={receipt} onClose={() => setReceipt(null)} onChange={onChange} />}
    </div>
  )
}

function ReceiptDialog({ p, onClose, onChange }: { p: Payment; onClose: () => void; onChange?: () => void }) {
  const { site, can } = useApp()
  const { busy, error, save } = useSave()
  const [cancelling, setCancelling] = useState(false)
  function cancel(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const body = formData(e.currentTarget)
    save(async () => { await api(`/payments/${p.id}/cancel`, { body }); onChange?.(); onClose() })
  }
  return (
    <Dialog title={`Receipt ${p.receipt_no}`} kind="receipt" onClose={onClose}>
      {p.cancelled_by && <p className="note">Cancelled by {p.cancelled_by}: {p.cancel_reason}</p>}
      <div><b>{site!.name}</b><p className="quiet">{day(p.paid_at)}, {clock(p.paid_at)}</p></div>
      <dl className="facts">
        <div><dt>Member</dt><dd>{p.member}</dd></div><div><dt>Plan</dt><dd>{p.plan}, {length(p.months)}</dd></div>
        {p.period_start && p.period_end
          ? <><div><dt>From</dt><dd>{day(p.period_start)}</dd></div><div><dt>Until</dt><dd>{day(p.period_end)}</dd></div></>
          : <div><dt>Type</dt><dd>Part payment. The plan starts when the rest is paid.</dd></div>}
        <div><dt>Paid by</dt><dd>{how[p.method]}</dd></div><div><dt>Taken by</dt><dd>{p.taken_by}</dd></div>
        <div><dt>Invoice</dt><dd>{p.invoice_no}</dd></div>
      </dl>
      <p className="num" style={{ fontSize: '2rem' }}>{rupees(p.amount)}</p>
      {!cancelling ? (
        <div className="row">
          <button className="btn" onClick={() => window.print()}><Printer size={17} />Print</button>
          {onChange && !p.cancelled_by && can('corrections') && <button className="btn risk" onClick={() => setCancelling(true)}>Cancel this payment</button>}
        </div>
      ) : (
        <form className="form block" onSubmit={cancel}>
          <p>{p.member} goes back to how they were before this payment, and their QR code changes. The receipt stays in the records as cancelled.</p>
          <Field label="Why?"><input name="reason" required maxLength={200} autoFocus /></Field>
          <ErrorText>{error}</ErrorText>
          <div className="row"><button className="btn risk" disabled={busy}>Cancel payment</button><button type="button" className="btn" onClick={() => setCancelling(false)}>Keep payment</button></div>
        </form>
      )}
    </Dialog>
  )
}

const SIZE = 50

function Receipts() {
  const [text, setText] = useState('')
  const [page, setPage] = useState(1)
  const q = useTyped(text)
  const { data, error, reload } = useLoad<Page<Payment>>(`/payments?page=${page}&size=${SIZE}&q=${encodeURIComponent(q)}`)
  return (
    <>
      <div><input className="pick" type="search" aria-label="Find payments by member" placeholder="Member name" value={text} onChange={(e) => { setText(e.target.value); setPage(1) }} /></div>
      {data ? <section className="card"><PaymentTable rows={data.items} onChange={reload} /></section> : <Loading error={error} />}
      {data && <Pager page={page} size={SIZE} total={data.total} go={setPage} />}
    </>
  )
}

const help = {
  invoices: 'A new invoice is made 7 days before each plan ends. Nobody gets two at once.',
  renewals: 'Members ask for these in their portal. Approving one makes their invoice.',
  slips: 'Check that the money is in the bank, then approve. The door opens for them straight away.',
  receipts: 'Every payment received. To cancel a wrong one, open its receipt.',
}

export default function Payments() {
  const [params, setParams] = useSearchParams()
  const todo = useTodo()
  const { can } = useApp()
  const all: [keyof typeof help, string, number?][] = [
    ...(can('payments') ? [['invoices', 'Invoices']] as ['invoices', string][] : []),
    ...(can('approvals') ? [['renewals', 'Renewal requests', todo?.renewals], ['slips', 'Payment slips', todo?.slips]] as ['renewals' | 'slips', string, number?][] : []),
    ...(can('payments') ? [['receipts', 'Receipts']] as ['receipts', string][] : []),
  ]
  const tab = all.find(([key]) => key === params.get('tab'))?.[0] ?? all[0][0]
  return (
    <>
      <Head title="Payments" text={help[tab]} />
      <Tabs now={tab} go={(t) => setParams(t === 'invoices' ? {} : { tab: t })} tabs={all} />
      {tab === 'renewals' ? <Renewals /> : tab === 'slips' ? <Slips /> : tab === 'receipts' ? <Receipts /> : <Invoices />}
    </>
  )
}
