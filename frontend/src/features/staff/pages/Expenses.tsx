import { useState, type FormEvent } from 'react'
import { Plus } from 'lucide-react'
import { api } from '@/lib/api'
import { day, rupees, todayIso } from '@/lib/format'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { Dialog, ErrorText, Field, formData, Head, Loading } from '@/components/ui'

interface Expense { id: number; label: string; category: string; amount: number; spent_on: string }

export default function Expenses() {
  const { data, error, reload } = useLoad<Expense[]>('/expenses')
  const [adding, setAdding] = useState(false)
  const [deleting, setDeleting] = useState<Expense | null>(null)
  const { busy, error: failed, save, setError } = useSave()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = formData(e.currentTarget)
    save(async () => { await api('/expenses', { body: { ...f, amount: Number(f.amount) } }); setAdding(false); reload() })
  }
  return (
    <>
      <Head title="Expenses"><button className="btn main" onClick={() => setAdding(true)}><Plus size={18} />Add expense</button></Head>
      {!data ? <Loading error={error} /> : (
        <section className="card scroll">
          {data.length ? <table>
            <thead><tr><th>Expense</th><th>Type</th><th>Date</th><th className="right">Amount</th><th><span className="sr">Delete</span></th></tr></thead>
            <tbody>{data.map((x) => <tr key={x.id}><td><b>{x.label}</b></td><td>{x.category}</td><td>{day(x.spent_on)}</td><td className="right">{rupees(x.amount)}</td><td className="right"><button className="btn small risk" onClick={() => { setError(''); setDeleting(x) }}>Delete</button></td></tr>)}</tbody>
          </table> : <p className="empty">No expenses yet. Add rent, salaries and bills to see your profit in Reports.</p>}
        </section>
      )}
      {deleting && (
        <Dialog title="Delete this expense?" onClose={() => setDeleting(null)}>
          <p>{deleting.label}, {rupees(deleting.amount)}, {day(deleting.spent_on)}</p>
          <ErrorText>{failed}</ErrorText>
          <div className="row">
            <button className="btn risk" disabled={busy} onClick={() => save(async () => { await api(`/expenses/${deleting.id}`, { method: 'DELETE' }); setDeleting(null); reload() })}>Delete expense</button>
            <button className="btn" onClick={() => setDeleting(null)}>Keep</button>
          </div>
        </Dialog>
      )}
      {adding && (
        <Dialog title="Add expense" onClose={() => setAdding(false)}>
          <form className="form" onSubmit={submit}>
            <Field label="What was it for?"><input name="label" required autoFocus /></Field>
            <div className="two">
              <Field label="Type"><select name="category">{['Rent', 'Salaries', 'Electricity', 'Equipment', 'Other'].map((c) => <option key={c}>{c}</option>)}</select></Field>
              <Field label="Amount in rupees"><input name="amount" type="number" min={1} required /></Field>
            </div>
            <Field label="Date"><input name="spent_on" type="date" defaultValue={todayIso()} max={todayIso()} required /></Field>
            <ErrorText>{failed}</ErrorText>
            <button className="btn main" disabled={busy}>Add expense</button>
          </form>
        </Dialog>
      )}
    </>
  )
}
