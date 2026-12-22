import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity, ArrowRight, Check, CircleAlert, Clock, Plus, ScanLine, Users, Wallet } from 'lucide-react'
import hero from '@/assets/photos/hero-cut.webp'
import { clock, format, rupees } from '@/lib/format'
import type { DoorEvent, Payment } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import { BarChart, Donut, LineChart } from '@/components/charts'
import { Loading, Stats, Visitor, type StatItem } from '@/components/ui'
import { PaymentTable } from './Payments'

interface Data {
  total: number; active: number; expired: number; expiring: number; new_this_month: number
  visits_today: number; visits_yesterday: number; taken_today: number | null; recent: Payment[] | null
  attendance: { day: string; count: number }[]; mix: { plan: string; count: number }[]
  revenue: { month: string; amount: number }[] | null; check_ins: DoorEvent[]
  period: { joined: number; weekly: boolean; new_members: { day: string; count: number }[] }
}
const periods = [['7d', 'Last 7 days'], ['30d', 'Last 30 days'], ['3mo', 'Last 3 months'], ['6mo', 'Last 6 months']]

export default function Overview() {
  const { me, base, can } = useApp()
  const [months, setMonths] = useState('6')
  const [week, setWeek] = useState('0')
  const [period, setPeriod] = useState('30d')
  const { data: d, error } = useLoad<Data>(`/overview?months=${months}&week=${week}&period=${period}`, 30000)
  if (!d) return <Loading error={error} />
  const all = (link: string, ...needs: string[]) => can(...needs) && <Link className="link" to={`${base}/${link}`}>View all<ArrowRight size={16} /></Link>
  const people = (status: string) => (can('members') ? `${base}/members${status}` : undefined)
  const stats: StatItem[] = [
    { label: 'Total Members', value: d.total, note: `${d.new_this_month} joined this month`, icon: Users, to: people('') },
    { label: 'Active Members', value: d.active, note: 'Current memberships', icon: Check, tone: 'green', to: people('?status=active') },
    { label: 'Expired Members', value: d.expired, note: 'Past expiry date', icon: CircleAlert, tone: 'red', to: people('?status=expired') },
    { label: 'Expiring Soon', value: d.expiring, note: 'Next 7 days', icon: Clock, to: people('?status=expiring') },
    { label: 'Today’s Attendance', value: d.visits_today, note: `${d.visits_yesterday} yesterday`, icon: Activity, tone: 'violet', to: can('attendance') ? `${base}/attendance` : undefined },
  ]
  if (d.taken_today !== null) stats.push({ label: 'Today’s Revenue', value: rupees(d.taken_today), note: 'Payments received', icon: Wallet, to: can('payments') ? `${base}/payments` : undefined })
  return (
    <>
      <section className="banner">
        <img src={hero} alt="" />
        <div>
          <span>Gym management system</span>
          <h1>Welcome back, {me!.name.split(' ')[0]}.</h1>
          <p>Here’s what’s happening at Muscle Beast Gym today.</p>
          <div className="row">
            {can('members') && <Link className="btn main" to={`${base}/members?add=1`}><Plus size={18} />Add Member</Link>}
            {can('door') && <Link className="btn" to={`${base}/access`}><ScanLine size={18} />Open QR Scanner</Link>}
          </div>
        </div>
      </section>

      <Stats items={stats} />

      <div className="grid-fit">
        {d.revenue && (
          <section className="card">
            <div className="card-head">
              <div><h2>Revenue Overview</h2><p>Payments received each month</p></div>
              <select className="pick" aria-label="Revenue period" value={months} onChange={(e) => setMonths(e.target.value)}>
                <option value="6">Last 6 months</option><option value="12">Last 12 months</option>
              </select>
            </div>
            <LineChart show={rupees} points={d.revenue.map((r) => ({ label: format(r.month, { month: 'short' }), full: format(r.month, { month: 'long', year: 'numeric' }), value: r.amount }))} />
          </section>
        )}
        <section className="card">
          <div className="card-head">
            <div><h2>Weekly Attendance</h2><p>Daily member check-ins</p></div>
            <select className="pick" aria-label="Attendance period" value={week} onChange={(e) => setWeek(e.target.value)}>
              <option value="0">Last 7 days</option><option value="1">7 days before</option>
            </select>
          </div>
          <BarChart names={['Visits']} show={(n) => `${n} visits`} groups={d.attendance.map((a) => ({ label: format(a.day, { weekday: 'short' }), full: format(a.day, { weekday: 'long', day: 'numeric', month: 'short' }), values: [a.count] }))} />
        </section>
      </div>

      <div className={d.recent ? 'grid-5-3' : 'grid-fit'}>
        {d.recent && (
          <section className="card">
            <div className="card-head"><div><h2>Recent Payments</h2><p>Latest membership payments</p></div>{all('payments?tab=receipts', 'payments')}</div>
            <PaymentTable rows={d.recent} compact />
          </section>
        )}
        <section className="card">
          <div className="card-head"><div><h2>Membership Distribution</h2><p>Active members by plan</p></div></div>
          {d.active ? <Donut parts={d.mix.map((m) => ({ name: m.plan, value: m.count }))} centre={<><b className="num">{d.active}</b><span className="quiet">active</span></>} />
            : <p className="empty">No active members yet.</p>}
        </section>
      </div>

      <div className="grid-5-3">
        <section className="card">
          <div className="card-head"><div><h2>New Members</h2><p>{d.period.joined} joined{d.period.weekly && ', each point is one week'}</p></div>
            <select className="pick" aria-label="New members period" value={period} onChange={(e) => setPeriod(e.target.value)}>{periods.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
          </div>
          <LineChart show={(n) => `${n} new`} points={d.period.new_members.map((p) => ({ label: format(p.day, { day: 'numeric', month: 'short' }), full: `${d.period.weekly ? 'Week from ' : ''}${format(p.day, { weekday: 'short', day: 'numeric', month: 'short' })}`, value: p.count }))} />
        </section>
        {can('attendance', 'door') && (
          <section className="card">
            <div className="card-head"><div><h2>Today’s Check-ins</h2><p>The latest first</p></div>{all('attendance', 'attendance')}</div>
            {d.check_ins.length ? <div className="scroll"><table><tbody>{d.check_ins.map((e) => <tr key={e.id}><td><Visitor e={e} /></td><td className="right">{clock(e.at)}</td></tr>)}</tbody></table></div> : <p className="empty">Nobody has come in yet today.</p>}
          </section>
        )}
      </div>
    </>
  )
}
