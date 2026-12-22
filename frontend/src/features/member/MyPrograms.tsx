import { useState } from 'react'
import { api } from '@/lib/api'
import { plural } from '@/lib/format'
import type { ProgramKind, ReadyProgram } from '@/types/api'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { ErrorText, Loading } from '@/components/ui'
import { itemText } from '@/lib/programs'

interface Mine extends ReadyProgram { assignment_id: number; given_by: string; today: number; done: string[] }

export default function MyPrograms({ kind }: { kind: ProgramKind }) {
  const { data, error } = useLoad<Mine[]>('/portal/programs')
  if (!data) return <Loading error={error} />
  const mine = data.find((p) => p.kind === kind)
  if (!mine) return <section className="card empty">{kind === 'workout' ? 'No workout plan yet. Ask your trainer for one.' : 'No meal plan yet. Ask your trainer for one.'}</section>
  return <Follow p={mine} />
}

function Follow({ p }: { p: Mine }) {
  const [at, setAt] = useState(p.today)
  const [done, setDone] = useState(() => new Set(p.done))
  const { error, save } = useSave()
  const items = p.days[at].items
  const count = items.filter((i) => done.has(i.id!)).length
  function tick(id: string, on: boolean) {
    const flip = (to: boolean) => setDone((now) => { const next = new Set(now); if (to) next.add(id); else next.delete(id); return next })
    flip(on) // straight away, and back again if it was not saved
    save(async () => {
      try { await api('/portal/ticks', { body: { assignment_id: p.assignment_id, item_id: id, done: on } }) } catch (e) { flip(!on); throw e }
    })
  }
  return (
    <section className="card pad form">
      <div><h1>{p.name}</h1><p className="quiet">From {p.given_by}. {p.note}</p></div>
      {p.days.length > 1 && <div className="tabs">{p.days.map((d, i) => <button key={i} aria-pressed={i === at} onClick={() => setAt(i)}>{d.name}</button>)}</div>}
      <div className="form" style={{ gap: '.5rem' }}>
        <p role="status">{count === items.length ? 'All done today. Well done!' : `${count} of ${plural(items.length, p.kind === 'workout' ? 'exercise' : 'meal')} done today`}</p>
        <div className="bar-fill"><i style={{ width: `${(count / items.length) * 100}%` }} /></div>
      </div>
      <ErrorText>{error}</ErrorText>
      <ul className="ticks">{items.map((i) => (
        <li key={i.id}><label><input type="checkbox" checked={done.has(i.id!)} onChange={(e) => tick(i.id!, e.target.checked)} /><span><b>{i.name}</b><span className="quiet">{itemText(i)}</span></span></label></li>
      ))}</ul>
    </section>
  )
}
