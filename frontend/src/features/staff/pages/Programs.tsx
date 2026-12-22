import { useState, type FormEvent } from 'react'
import { Plus, X } from 'lucide-react'
import { api } from '@/lib/api'
import { day, plural } from '@/lib/format'
import type { Item, Program, ProgramDay, ProgramKind, ReadyProgram } from '@/types/api'
import { itemText, summary } from '@/lib/programs'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import MemberPicker from '@/components/MemberPicker'
import { Dialog, ErrorText, Field, Head, Loading, Person } from '@/components/ui'

interface Follower { assignment_id: number; member_id: number; member: string; starts_on: string; given_by: string; active_days: number; last_tick: string | null }
interface Detail extends Program { members: Follower[] }

const words = {
  workout: { title: 'Workout Plans', text: 'Build a plan, give it to members, and they tick off each exercise on their phone.', item: 'exercise' },
  meal: { title: 'Meal Plans', text: 'Build a plan, give it to members, and they tick off each meal on their phone.', item: 'food' },
}
const MEALS = ['Breakfast', 'Lunch', 'Snack', 'Dinner']
export default function Programs({ kind }: { kind: ProgramKind }) {
  const { data, error, reload } = useLoad<Program[]>(`/programs?kind=${kind}`)
  const ready = useLoad<ReadyProgram[]>(`/programs/ready?kind=${kind}`).data
  const [edit, setEdit] = useState<(ReadyProgram & { id?: number }) | null>(null)
  const [open, setOpen] = useState<number | null>(null)
  const w = words[kind]
  const blank = (): ReadyProgram => ({ kind, name: '', note: '', days: [{ name: 'Day 1', items: [newItem(kind)] }] })
  const start = data && ready?.filter((r) => !data.some((p) => p.name === r.name))
  return (
    <>
      <Head title={w.title} text={w.text}><button className="btn main" onClick={() => setEdit(blank())}><Plus size={18} />Create plan</button></Head>
      {!data ? <Loading error={error} /> : data.length > 0 && (
        <section className="card scroll"><table>
          <thead><tr><th>Plan</th><th>Size</th><th>Members</th><th><span className="sr">Open</span></th></tr></thead>
          <tbody>{data.map((p) => (
            <tr key={p.id}>
              <td><button className="person" onClick={() => setOpen(p.id)}>{p.name}</button></td><td>{summary(p)}</td><td>{p.followers ? plural(p.followers, 'member') : <span className="quiet">Nobody yet</span>}</td>
              <td className="right"><span className="actions"><button className="btn small" aria-label={`Edit ${p.name}`} onClick={() => setEdit(p)}>Edit</button><button className="btn small" aria-label={`Open ${p.name}`} onClick={() => setOpen(p.id)}>Open</button></span></td>
            </tr>
          ))}</tbody>
        </table></section>
      )}
      {start && start.length > 0 && <>
        <h2>{data.length ? 'More ready-made plans' : 'No plans yet. Start from a ready-made one'}</h2>
        <div className="ready">{start.map((r) => <button className="card" key={r.name} onClick={() => setEdit(r)}><b>{r.name}</b><span className="quiet">{summary(r)}</span></button>)}</div>
      </>}
      {edit && <Editor program={edit} onClose={() => setEdit(null)} onDone={() => { setEdit(null); reload() }} />}
      {open && <ProgramPanel key={open} id={open} onClose={() => setOpen(null)} onChange={reload} />}
    </>
  )
}

const newItem = (kind: ProgramKind, at = 0): Item => (kind === 'workout' ? { name: '', sets: 3, reps: '10', rest: 60 } : { name: '', meal: MEALS[at % 4], kcal: null })
const number = (v: string) => (v === '' ? null : Number(v))

function Editor({ program, onClose, onDone }: { program: ReadyProgram & { id?: number }; onClose: () => void; onDone: () => void }) {
  const { kind } = program
  const [name, setName] = useState(program.name)
  const [note, setNote] = useState(program.note)
  const [days, setDays] = useState(() => structuredClone(program.days))
  const { busy, error, save } = useSave()
  const change = (f: (draft: ProgramDay[]) => void) => setDays((now) => { const next = structuredClone(now); f(next); return next })
  function submit(e: FormEvent) {
    e.preventDefault()
    const body = { kind, name, note, days }
    save(async () => { await api(program.id ? `/programs/${program.id}` : '/programs', { method: program.id ? 'PUT' : 'POST', body }); onDone() })
  }
  return (
    <Dialog title={program.id ? `Edit ${program.name}` : kind === 'workout' ? 'New workout plan' : 'New meal plan'} kind="wide" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Plan name"><input value={name} onChange={(e) => setName(e.target.value)} maxLength={80} required autoFocus /></Field>
        <Field label="Advice for the member"><input value={note} onChange={(e) => setNote(e.target.value)} maxLength={300} /></Field>
        {days.map((d, i) => {
          const where = `${d.name || `day ${i + 1}`}`
          return (
            <fieldset className="day-edit" key={i}>
              <legend className="sr">Day {i + 1}</legend>
              <div className="row" style={{ justifyContent: 'space-between', alignItems: 'end' }}>
                <Field label={`Day ${i + 1}`}><input value={d.name} maxLength={40} required onChange={(e) => change((x) => { x[i].name = e.target.value })} /></Field>
                {days.length > 1 && <button type="button" className="btn small risk" aria-label={`Remove day ${i + 1}`} onClick={() => change((x) => { x.splice(i, 1) })}>Remove day</button>}
              </div>
              <div className={`line-edit line-names ${kind}`} aria-hidden="true">{(kind === 'workout' ? ['Exercise', 'Sets', 'Times', 'Rest (s)'] : ['Meal', 'Food', 'kcal']).map((h) => <span key={h}>{h}</span>)}</div>
              {d.items.map((item, j) => {
                const set = (values: Partial<Item>) => change((x) => { Object.assign(x[i].items[j], values) })
                const nth = `${j + 1} on ${where}`
                return (
                  <div className={`line-edit ${kind}`} key={j}>
                    {kind === 'workout' ? <>
                      <input aria-label={`Exercise ${nth}`} value={item.name} maxLength={120} required onChange={(e) => set({ name: e.target.value })} />
                      <input aria-label={`Sets for ${nth}`} type="number" min={1} max={20} required value={item.sets ?? ''} onChange={(e) => set({ sets: number(e.target.value) })} />
                      <input aria-label={`Times for ${nth}`} value={item.reps} maxLength={40} required onChange={(e) => set({ reps: e.target.value })} />
                      <input aria-label={`Rest in seconds for ${nth}`} type="number" min={0} max={900} value={item.rest ?? ''} onChange={(e) => set({ rest: number(e.target.value) })} />
                    </> : <>
                      <select aria-label={`Meal ${nth}`} value={item.meal} onChange={(e) => set({ meal: e.target.value })}>{MEALS.map((m) => <option key={m}>{m}</option>)}</select>
                      <input aria-label={`Food ${nth}`} value={item.name} maxLength={120} required onChange={(e) => set({ name: e.target.value })} />
                      <input aria-label={`Energy in kcal for ${nth}`} type="number" min={0} max={5000} value={item.kcal ?? ''} onChange={(e) => set({ kcal: number(e.target.value) })} />
                    </>}
                    <button type="button" className="icon-btn" aria-label={`Remove ${words[kind].item} ${nth}`} disabled={d.items.length === 1} onClick={() => change((x) => { x[i].items.splice(j, 1) })}><X size={17} /></button>
                  </div>
                )
              })}
              <div><button type="button" className="btn small" aria-label={`Add ${words[kind].item} to ${where}`} disabled={d.items.length >= 30} onClick={() => change((x) => { x[i].items.push(newItem(kind, d.items.length)) })}><Plus size={16} />Add {words[kind].item}</button></div>
            </fieldset>
          )
        })}
        <div><button type="button" className="btn" disabled={days.length >= 14} onClick={() => change((x) => { x.push({ name: `Day ${x.length + 1}`, items: [newItem(kind)] }) })}><Plus size={17} />Add day</button></div>
        <ErrorText>{error}</ErrorText>
        <div className="row"><button className="btn main" disabled={busy}>Save plan</button><button type="button" className="btn" onClick={onClose}>Close without saving</button></div>
      </form>
    </Dialog>
  )
}

function ProgramPanel({ id, onClose, onChange }: { id: number; onClose: () => void; onChange: () => void }) {
  const { data: p, error: loadError, reload } = useLoad<Detail>(`/programs/${id}`)
  const { busy, error, save } = useSave()
  const [deleting, setDeleting] = useState(false)
  const [done, setDone] = useState('')
  const act = (path: string, message: string, options: { method?: string; body?: unknown }) => save(async () => { setDone(''); await api(path, options); setDone(message); reload(); onChange() })
  return (
    <Dialog title={p?.name ?? 'Plan'} kind="panel" onClose={onClose}>
      {!p ? <p className="quiet">{loadError || 'Loading'}</p> : <>
        {p.note && <p>{p.note}</p>}
        <section className="form">
          <h2>Members on this plan</h2>
          {p.members.length ? <ul className="lines">{p.members.map((m) => (
            <li key={m.assignment_id}>
              <span><Person id={m.member_id} name={m.member} /><br /><span className="quiet">{m.active_days ? `Active on ${plural(m.active_days, 'day')} of the last 7` : m.last_tick ? `Last active ${day(m.last_tick)}` : `Given ${day(m.starts_on)}, not started`}</span></span>
              <button className="btn small" disabled={busy} aria-label={`Take from ${m.member}`} onClick={() => act(`/assignments/${m.assignment_id}`, `${m.member} no longer has this plan.`, { method: 'DELETE' })}>Take away</button>
            </li>
          ))}</ul> : <p className="quiet">Nobody yet.</p>}
          <MemberPicker label="Give this plan to" hint={`It replaces their ${p.kind === 'workout' ? 'workout' : 'meal'} plan if they have one.`} busy={busy} onPick={(m) => act(`/programs/${id}/members`, `${m.name} has this plan now. They see it in their portal.`, { body: { member_id: m.id } })} />
          {done && <p className="note" role="status">{done}</p>}
          <ErrorText>{error}</ErrorText>
        </section>
        {p.days.map((d, i) => (
          <section className="block" key={i}><h2>{d.name}</h2><ul className="lines">{d.items.map((x) => <li key={x.id}><span><b>{x.name}</b><br /><span className="quiet">{itemText(x)}</span></span></li>)}</ul></section>
        ))}
        <section className="block">
          {deleting ? <><p>{p.members.length ? `${plural(p.members.length, 'member')} will no longer see it.` : 'Nobody uses it.'} This cannot be undone.</p>
            <div className="row"><button className="btn risk" disabled={busy} onClick={() => save(async () => { await api(`/programs/${id}`, { method: 'DELETE' }); onChange(); onClose() })}>Delete plan</button><button className="btn" onClick={() => setDeleting(false)}>Keep</button></div></>
            : <div><button className="btn risk" onClick={() => setDeleting(true)}>Delete this plan</button></div>}
        </section>
      </>}
    </Dialog>
  )
}
