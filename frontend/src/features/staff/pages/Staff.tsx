import { useState, type FormEvent } from 'react'
import { Dumbbell, Fingerprint, KeyRound, Plus, Users, Wallet } from 'lucide-react'
import { api } from '@/lib/api'
import { clock, day, rupees, showPhone, todayIso } from '@/lib/format'
import type { DoorEvent } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { Dialog, ErrorText, Field, formData, Head, initials, Loading, Stats } from '@/components/ui'

interface Person {
  id: number; name: string; email: string; phone: string; position: string; department: string; salary: number
  branch_id: number | null; branch: string | null; joined_on: string; active: boolean; finger_no: number | null
  role: 'owner' | 'reception' | null; you: boolean
}
interface Detail extends Person { salaries: { id: number; label: string; amount: number; spent_on: string }[]; visits: DoorEvent[] }
const roles = { owner: 'Owner', reception: 'Reception' }
const unique = (list: string[]) => [...new Set(list.filter(Boolean))].sort()

export default function Staff() {
  const { data, error, reload } = useLoad<Person[]>('/staff')
  const [adding, setAdding] = useState(false)
  const [open, setOpen] = useState<number | null>(null)
  const [f, setF] = useState({ text: '', department: '', show: 'active' })
  const here = data?.filter((p) => p.active) ?? []
  const shown = data?.filter((p) => (f.show === 'active') === p.active && (!f.department || p.department === f.department)
    && `${p.name} ${p.email} ${p.phone}`.toLowerCase().includes(f.text.trim().toLowerCase()))
  return (
    <>
      <Head title="Staff Management" text="Everyone who works here. Only people who use a portal need a login.">
        <button className="btn main" onClick={() => setAdding(true)}><Plus size={18} />Add staff</button>
      </Head>
      {!data || !shown ? <Loading error={error} /> : <>
        <Stats items={[
          { label: 'Active Staff', value: here.length, note: `${data.length - here.length} have left`, icon: Users, tone: 'green' },
          { label: 'Trainers', value: here.filter((p) => /trainer|coach/i.test(p.position)).length, note: 'By position', icon: Dumbbell },
          { label: 'Can Log In', value: here.filter((p) => p.role).length, note: 'Owners and reception', icon: KeyRound, tone: 'violet' },
          { label: 'Monthly Salaries', value: rupees(here.reduce((a, p) => a + p.salary, 0)), note: 'Everyone working here', icon: Wallet },
        ]} />
        <div className="filters">
          <Field label="Find"><input type="search" placeholder="Name, email or phone" value={f.text} onChange={(e) => setF({ ...f, text: e.target.value })} /></Field>
          <Field label="Department"><select value={f.department} onChange={(e) => setF({ ...f, department: e.target.value })}><option value="">All departments</option>{unique(data.map((p) => p.department)).map((d) => <option key={d}>{d}</option>)}</select></Field>
          <Field label="Show"><select value={f.show} onChange={(e) => setF({ ...f, show: e.target.value })}><option value="active">Working here</option><option value="left">Have left</option></select></Field>
        </div>
        <section className="card scroll">
          {shown.length ? <table>
            <thead><tr><th>Name</th><th>Position</th><th>Department</th><th>Phone</th><th>Branch</th><th>Login</th><th>Finger number</th><th><span className="sr">Open</span></th></tr></thead>
            <tbody>{shown.map((p) => (
              <tr key={p.id}>
                <td><button className="person" onClick={() => setOpen(p.id)}><span className="face">{initials(p.name)}</span>{p.name}{p.you && ' (you)'}</button></td>
                <td>{p.position}</td><td>{p.department}</td><td>{showPhone(p.phone)}</td><td>{p.branch ?? 'All branches'}</td>
                <td>{p.role ? roles[p.role] : <span className="quiet">None</span>}</td><td>{p.finger_no ?? <span className="quiet">None</span>}</td>
                <td className="right"><button className="btn small" aria-label={`Open ${p.name}`} onClick={() => setOpen(p.id)}>Open</button></td>
              </tr>
            ))}</tbody>
          </table> : <p className="empty">Nobody matches.</p>}
        </section>
      </>}
      {adding && data && <AddStaff people={data} onClose={() => setAdding(false)} onDone={() => { setAdding(false); reload() }} />}
      {open && data && <StaffPanel key={open} id={open} people={data} onClose={() => setOpen(null)} onChange={reload} />}
    </>
  )
}

function Details({ p, people }: { p?: Person; people: Person[] }) {
  const { me } = useApp()
  return (
    <>
      <Field label="Full name"><input name="name" defaultValue={p?.name} required autoFocus /></Field>
      <div className="two">
        <Field label="Position"><input name="position" list="positions" placeholder="Trainer" defaultValue={p?.position} maxLength={60} /></Field>
        <Field label="Department"><input name="department" list="departments" placeholder="Fitness" defaultValue={p?.department} maxLength={60} /></Field>
        <Field label="Phone number"><input name="phone" type="tel" defaultValue={p?.phone} /></Field>
        <Field label="Branch"><select name="branch_id" defaultValue={p?.branch_id ?? ''}><option value="">All branches</option>{me!.branches.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select></Field>
        <Field label="Started"><input name="joined_on" type="date" defaultValue={p?.joined_on ?? todayIso()} required /></Field>
        <Field label="Salary each month"><input name="salary" type="number" min={0} defaultValue={p?.salary ?? 0} required /></Field>
      </div>
      <datalist id="positions">{unique(['Trainer', 'Head trainer', 'Cashier', 'Cleaner', ...people.map((x) => x.position)]).map((x) => <option key={x} value={x} />)}</datalist>
      <datalist id="departments">{unique(['Fitness', 'Office', ...people.map((x) => x.department)]).map((x) => <option key={x} value={x} />)}</datalist>
    </>
  )
}
const details = (f: Record<string, string>) => ({
  name: f.name, position: f.position, department: f.department, phone: f.phone, joined_on: f.joined_on,
  salary: Number(f.salary), branch_id: f.branch_id ? Number(f.branch_id) : null,
})

function LoginFields({ email }: { email?: string }) {
  return (
    <>
      <Field label="Email" hint="They log in with this."><input name="email" type="email" defaultValue={email} required /></Field>
      <div className="two">
        <Field label="Password" hint="At least 8 characters."><input name="password" type="password" autoComplete="new-password" minLength={8} required /></Field>
        <Field label="They can" hint="Settings decides what reception can use."><select name="role"><option value="reception">Work at reception</option><option value="owner">Do everything (owner)</option></select></Field>
      </div>
    </>
  )
}

function AddStaff({ people, onClose, onDone }: { people: Person[]; onClose: () => void; onDone: () => void }) {
  const { busy, error, save } = useSave()
  const [login, setLogin] = useState(false)
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = formData(e.currentTarget)
    const more = login ? { email: f.email, password: f.password, role: f.role } : {}
    save(async () => { await api('/staff', { body: { ...details(f), ...more } }); onDone() })
  }
  return (
    <Dialog title="Add staff" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Details people={people} />
        <label className="check"><input type="checkbox" checked={login} onChange={(e) => setLogin(e.target.checked)} />They need to log in to a portal</label>
        {login && <LoginFields />}
        <ErrorText>{error}</ErrorText>
        <button className="btn main" disabled={busy}>Add staff</button>
      </form>
    </Dialog>
  )
}

function StaffPanel({ id, people, onClose, onChange }: { id: number; people: Person[]; onClose: () => void; onChange: () => void }) {
  const { site } = useApp()
  const { data: p, error: loadError, reload } = useLoad<Detail>(`/staff/${id}`)
  const { busy, error, save, setError } = useSave()
  const [form, setForm] = useState<'edit' | 'login' | 'password' | 'salary' | 'remove' | null>(null)
  const [done, setDone] = useState('')
  const show = (next: typeof form) => { setError(''); setDone(''); setForm(next) }
  const send = (path: string, message: string, options: { method?: string; body?: unknown }) => save(async () => {
    await api(`/staff/${id}${path}`, options)
    setForm(null); setDone(message); reload(); onChange()
  })
  const submit = (f: (v: Record<string, string>) => void) => (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); f(formData(e.currentTarget)) }
  const back = <button type="button" className="btn" onClick={() => show(null)}>Go back</button>
  const problem = <ErrorText>{error}</ErrorText>
  return (
    <Dialog title={p?.name ?? 'Staff'} kind="panel" onClose={onClose}>
      {!p ? <p className="quiet">{loadError || 'Loading'}</p> : form === 'edit' ? (
        <form className="form" onSubmit={submit((f) => send('', 'Details saved.', { method: 'PUT', body: details(f) }))}>
          <Details p={p} people={people} />{problem}
          <div className="row"><button className="btn main" disabled={busy}>Save details</button>{back}</div>
        </form>
      ) : form === 'remove' ? (
        <div className="form">
          <p>{p.name} loses access to {site!.name} now, and the door no longer opens for their finger. Their record, salaries and the payments they took stay.</p>{problem}
          <div className="row"><button className="btn risk" disabled={busy} onClick={() => send('', 'Removed.', { method: 'DELETE' })}>Remove {p.name.split(' ')[0]}</button>{back}</div>
        </div>
      ) : <>
        {done && <p className="note" role="status">{done}</p>}
        {!p.active && <p className="note">{p.name} no longer works here.<button className="btn small" disabled={busy} onClick={() => send('/return', 'Working here again.', { method: 'POST' })}>Bring back</button></p>}
        <dl className="facts">
          <div><dt>Position</dt><dd>{p.position || 'Not set'}</dd></div><div><dt>Department</dt><dd>{p.department || 'Not set'}</dd></div>
          <div><dt>Phone</dt><dd>{showPhone(p.phone) || 'Not set'}</dd></div><div><dt>Branch</dt><dd>{p.branch ?? 'All branches'}</dd></div>
          <div><dt>Started</dt><dd>{day(p.joined_on)}</dd></div><div><dt>Salary each month</dt><dd>{rupees(p.salary)}</dd></div>
        </dl>
        {!form && problem}
        {p.active && <div className="row"><button className="btn small" onClick={() => show('edit')}>Edit details</button>{!p.you && <button className="btn small risk" onClick={() => show('remove')}>Remove from staff</button>}</div>}

        {p.active && <section className="block">
          <h2>Login</h2>
          {form === 'login' ? (
            <form className="form" onSubmit={submit((f) => send('/login', 'They can log in now.', { body: f }))}><LoginFields email={p.email} />{problem}<div className="row"><button className="btn main" disabled={busy}>Give login</button>{back}</div></form>
          ) : form === 'password' ? (
            <form className="form" onSubmit={submit((f) => send('/password', 'New password saved.', { body: f }))}>
              <Field label="New password" hint="At least 8 characters. They are logged out everywhere."><input name="password" type="password" autoComplete="new-password" minLength={8} required autoFocus /></Field>{problem}
              <div className="row"><button className="btn main" disabled={busy}>Save password</button>{back}</div>
            </form>
          ) : p.role ? <>
            <p>{roles[p.role]}, {p.email}</p>
            {!p.you && <div className="row"><button className="btn" onClick={() => show('password')}>Set password</button><button className="btn risk" disabled={busy} onClick={() => send('/login', 'They can no longer log in.', { method: 'DELETE' })}>Remove login</button></div>}
          </> : <><p className="quiet">{p.name.split(' ')[0]} cannot log in.</p><div><button className="btn" onClick={() => show('login')}>Give login</button></div></>}
        </section>}

        {p.active && <section className="block">
          <h2>Fingerprint</h2>
          {p.finger_no ? <p>Saved as number <b>{p.finger_no}</b> on the door reader.</p>
            : <><p className="quiet">Save their finger on the reader under the number you get here.</p><div><button className="btn" disabled={busy} onClick={() => send('/finger', 'Fingerprint number created. Save the finger on the reader now.', { method: 'POST' })}><Fingerprint size={18} />Add fingerprint</button></div></>}
        </section>}

        <section className="block">
          <h2>Salary</h2>
          {form === 'salary' ? (
            <form className="form" onSubmit={submit((f) => send('/salary', 'Salary saved. It is also in Expenses.', { body: { ...f, amount: Number(f.amount) } }))}>
              <div className="two"><Field label="Amount in rupees"><input name="amount" type="number" min={1} defaultValue={p.salary || undefined} required autoFocus /></Field><Field label="Paid on"><input name="spent_on" type="date" defaultValue={todayIso()} max={todayIso()} required /></Field></div>
              <Field label="Note"><input name="note" placeholder="December" maxLength={60} /></Field>{problem}
              <div className="row"><button className="btn main" disabled={busy}>Save salary</button>{back}</div>
            </form>
          ) : <>
            {p.salaries.length ? <ul className="lines">{p.salaries.map((s) => <li key={s.id}><span>{day(s.spent_on)}<br /><span className="quiet">{s.label}</span></span><b className="num">{rupees(s.amount)}</b></li>)}</ul> : <p className="quiet">No salaries saved yet.</p>}
            {p.active && <div><button className="btn" onClick={() => show('salary')}>Pay salary</button></div>}
          </>}
        </section>
        <section className="block">
          <h2>Last scans at the door</h2>
          {p.visits.length ? <ul className="lines">{p.visits.map((v) => <li key={v.id}><span>{day(v.at)}, {clock(v.at)}</span><span className={v.granted ? 'quiet' : 'error'}>{!v.granted ? v.reason : v.direction === 'in' ? 'Came in' : 'Went out'}</span></li>)}</ul> : <p className="quiet">None yet.</p>}
        </section>
      </>}
    </Dialog>
  )
}
