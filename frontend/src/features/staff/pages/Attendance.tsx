import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { CalendarCheck, LogOut, TrendingUp, TriangleAlert, Users } from 'lucide-react'
import { api } from '@/lib/api'
import { clock, day, format, plural, todayIso } from '@/lib/format'
import type { DoorEvent, Page } from '@/types/api'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { useTyped } from '@/hooks/useTyped'
import Pager from '@/components/Pager'
import { ErrorText, Head, Loading, Person, Stats, Tabs, Visitor } from '@/components/ui'

export const methods = { qr: 'QR code', finger: 'Fingerprint', desk: 'Reception' }
interface Data { people: number; inside: DoorEvent[]; unknown: number; month: number; visits: DoorEvent[]; visit_hours: number }
interface Row { id: number; name: string; expires_on: string | null; visits: number; last: string | null }

export default function Attendance() {
  const [params, setParams] = useSearchParams()
  const [date, setDate] = useState(todayIso)
  const tab = params.get('tab') === 'members' ? 'members' : 'day'
  return (
    <>
      <Head title="Attendance">
        <input className="pick" type="date" aria-label="Date" max={todayIso()} value={date} onChange={(e) => e.target.value && setDate(e.target.value)} />
      </Head>
      <Tabs now={tab} go={(t) => setParams(t === 'day' ? {} : { tab: t })} tabs={[['day', 'Day'], ['members', 'By member']]} />
      {tab === 'day' ? <DayView date={date} /> : <ByMember date={date} />}
    </>
  )
}

function DayView({ date }: { date: string }) {
  const { data, error, reload } = useLoad<Data>(`/attendance?day=${date}`, 15000)
  const { busy, error: failed, save } = useSave()
  const out = (e: DoorEvent) => save(async () => { await api('/door/check-in', { body: { method: 'desk', code: String(e.member_id), direction: 'out' } }); reload() })
  if (!data) return <Loading error={error} />
  const today = date === todayIso()
  return (
    <>
      <Stats items={[
        { label: 'People', value: data.people, note: 'Came on this day', icon: CalendarCheck },
        { label: 'Currently In', value: today ? data.inside.length : 'No data', note: today ? `Came in the last ${data.visit_hours} hours` : 'Only for today', icon: Users, tone: 'violet' },
        { label: 'Not Recognised', value: data.unknown, note: 'Unknown codes or fingers', icon: TriangleAlert, tone: 'red' },
        { label: 'This Month', value: data.month, note: `Visits in ${format(date, { month: 'long' })}`, icon: TrendingUp, tone: 'green' },
      ]} />
      <ErrorText>{failed}</ErrorText>
      {today && (
        <section className="card">
          <div className="card-head"><div><h2>In the gym now</h2><p>Someone who forgets to check out drops off the list after {data.visit_hours} hours.</p></div></div>
          {data.inside.length ? <div className="scroll"><table>
            <thead><tr><th>Person</th><th>Came in</th><th>Branch</th><th><span className="sr">Check out</span></th></tr></thead>
            <tbody>{data.inside.map((e) => (
              <tr key={e.id}><td><Visitor e={e} /></td><td>{clock(e.at)}</td><td>{e.branch}</td>
                <td className="right">{e.member_id && <button className="btn small" disabled={busy} aria-label={`Check out ${e.name}`} onClick={() => out(e)}><LogOut size={16} />Check out</button>}</td></tr>
            ))}</tbody>
          </table></div> : <p className="empty">Nobody is in right now.</p>}
        </section>
      )}
      <section className="card">
        <div className="card-head"><div><h2>Scans on {day(date)}</h2></div></div>
        {data.visits.length ? <div className="scroll"><table>
          <thead><tr><th>Person</th><th>Time</th><th>In or out</th><th>Used</th><th>Plan</th><th>Branch</th></tr></thead>
          <tbody>{data.visits.map((e) => <tr key={e.id}><td><Visitor e={e} /></td><td>{clock(e.at)}</td><td>{e.direction === 'in' ? 'In' : 'Out'}</td><td>{methods[e.method]}</td><td>{e.plan}</td><td>{e.branch}</td></tr>)}</tbody>
        </table></div> : <p className="empty">Nobody came in on this day.</p>}
      </section>
    </>
  )
}

const SIZE = 50

function ByMember({ date }: { date: string }) {
  const [text, setText] = useState('')
  const [page, setPage] = useState(1)
  const q = useTyped(text)
  const { data, error } = useLoad<Page<Row>>(`/attendance/members?day=${date}&page=${page}&size=${SIZE}&q=${encodeURIComponent(q)}`)
  const month = format(date, { month: 'long', year: 'numeric' })
  return (
    <>
      <div><input className="pick" type="search" aria-label="Find a member" placeholder="Member name" value={text} onChange={(e) => { setText(e.target.value); setPage(1) }} /></div>
      {!data ? <Loading error={error} /> : <section className="card scroll">
        {data.items.length ? <table>
          <thead><tr><th>Member</th><th>Visits in {month}</th><th>Last visit in {month}</th><th>Paid until</th></tr></thead>
          <tbody>{data.items.map((m) => <tr key={m.id}><td><Person id={m.id} name={m.name} /></td><td>{plural(m.visits, 'visit')}</td><td>{m.last ? `${day(m.last)}, ${clock(m.last)}` : <span className="quiet">Did not come</span>}</td><td>{m.expires_on && day(m.expires_on)}</td></tr>)}</tbody>
        </table> : <p className="empty">Nobody matches.</p>}
      </section>}
      {data && <Pager page={page} size={SIZE} total={data.total} go={setPage} />}
    </>
  )
}
