import { useState, type FormEvent } from 'react'
import { CircleCheck, Layers, Plus, Users } from 'lucide-react'
import { api } from '@/lib/api'
import { length, people, rupees } from '@/lib/format'
import type { StaffPlan } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { Dialog, ErrorText, Field, formData, Head, Loading, Stats } from '@/components/ui'

export default function Plans() {
  const owner = useApp().can('plans')
  const { data, error, reload } = useLoad<StaffPlan[]>('/plans')
  const [edit, setEdit] = useState<StaffPlan | 'new' | null>(null)
  const [f, setF] = useState({ text: '', sale: 'all', size: 'all', months: 'all' })
  const set = (key: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [key]: e.target.value })
  const shown = data?.filter((p) =>
    `${p.name} ${p.note} ${p.price}`.toLowerCase().includes(f.text.trim().toLowerCase())
    && (f.sale === 'all' || p.active === (f.sale === 'yes'))
    && (f.size === 'all' || (f.size === 'one' ? p.people === 1 : p.people > 1))
    && (f.months === 'all' || p.months === Number(f.months)))
  const selling = data?.filter((p) => p.active) ?? []
  return (
    <>
      <Head title="Membership Plans" text="These prices show on your website and in Register now.">
        {owner && <button className="btn main" onClick={() => setEdit('new')}><Plus size={18} />Add plan</button>}
      </Head>
      {!data || !shown ? <Loading error={error} /> : <>
        <Stats items={[
          { label: 'Total Plans', value: data.length, note: 'All membership plans', icon: Layers },
          { label: 'Active Plans', value: selling.length, note: 'On sale now', icon: CircleCheck, tone: 'green' },
          { label: 'Active Members', value: data.reduce((a, p) => a + p.members, 0), note: 'On all plans', icon: Users, tone: 'violet' },
        ]} />
        <div className="filters">
          <Field label="Find"><input type="search" placeholder="Name, price or what it includes" value={f.text} onChange={set('text')} /></Field>
          <Field label="For"><select value={f.size} onChange={set('size')}><option value="all">Everyone</option><option value="one">One person</option><option value="more">Couple or group</option></select></Field>
          <Field label="Length"><select value={f.months} onChange={set('months')}><option value="all">Any length</option>{[...new Set(data.map((p) => p.months))].sort((a, b) => a - b).map((m) => <option key={m} value={m}>{length(m)}</option>)}</select></Field>
          <Field label="On sale"><select value={f.sale} onChange={set('sale')}><option value="all">Yes and no</option><option value="yes">Yes</option><option value="no">No</option></select></Field>
        </div>
        <section className="card scroll">
          {shown.length ? <table>
            <thead><tr><th>Plan</th><th>Length</th><th>For</th><th className="right">Price</th><th className="right">Active members</th><th>Includes</th><th>On sale</th><th><span className="sr">Edit</span></th></tr></thead>
            <tbody>{shown.map((p) => (
              <tr key={p.id}>
                <td><b>{p.name}</b></td><td>{length(p.months)}</td><td>{people(p.people)}</td><td className="right">{rupees(p.price)}</td><td className="right">{p.members}</td><td className="quiet wrap">{p.note}</td>
                <td><span className={`tag ${p.active ? 'good' : ''}`}>{!p.active ? 'No' : p.public ? 'Yes' : 'Only at reception'}</span></td>
                <td className="right">{owner && <button className="btn small" onClick={() => setEdit(p)}>Edit</button>}</td>
              </tr>
            ))}</tbody>
          </table> : <p className="empty">No plans match.</p>}
        </section>
      </>}
      {edit && <PlanForm plan={edit === 'new' ? null : edit} onClose={() => setEdit(null)} onDone={() => { setEdit(null); reload() }} />}
    </>
  )
}

function PlanForm({ plan, onClose, onDone }: { plan: StaffPlan | null; onClose: () => void; onDone: () => void }) {
  const { busy, error, save } = useSave()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = formData(e.currentTarget)
    const body = {
      name: f.name, months: Number(f.months), price: Number(f.price), people: Number(f.people), note: f.note,
      public: f.public === 'on', active: plan ? f.active === 'on' : true,
    }
    save(async () => { await api(plan ? `/plans/${plan.id}` : '/plans', { method: plan ? 'PUT' : 'POST', body }); onDone() })
  }
  return (
    <Dialog title={plan ? `Edit ${plan.name}` : 'Add plan'} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Name"><input name="name" defaultValue={plan?.name} required autoFocus /></Field>
        <div className="two">
          <Field label="Months"><input name="months" type="number" min={1} max={24} defaultValue={plan?.months ?? 1} required /></Field>
          <Field label="Price in rupees"><input name="price" type="number" min={0} defaultValue={plan?.price} required /></Field>
        </div>
        <Field label="How many people" hint="2 for a couple, more for a family or team. The price is for all of them together."><input name="people" type="number" min={1} max={20} defaultValue={plan?.people ?? 1} required /></Field>
        <Field label="What it includes"><input name="note" defaultValue={plan?.note} /></Field>
        <label className="check"><input type="checkbox" name="public" defaultChecked={plan?.public ?? true} />Show on the website</label>
        {plan && <label className="check"><input type="checkbox" name="active" defaultChecked={plan.active} />On sale</label>}
        {plan && <p className="quiet">A new price applies to invoices that are not paid yet, and to new ones. Past payments do not change.</p>}
        <ErrorText>{error}</ErrorText>
        <button className="btn main" disabled={busy}>{plan ? 'Save changes' : 'Add plan'}</button>
      </form>
    </Dialog>
  )
}
