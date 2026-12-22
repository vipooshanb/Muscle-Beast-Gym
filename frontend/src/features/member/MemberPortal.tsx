import { useEffect, useState } from 'react'
import { Navigate, NavLink, Route, Routes, useNavigate } from 'react-router-dom'
import { CalendarCheck, CreditCard, Dumbbell, Hourglass, LifeBuoy, LogOut, QrCode, Utensils, type LucideIcon } from 'lucide-react'
import '@fontsource-variable/archivo/wdth.css'
import './member.css'
import hero from '@/assets/photos/hero-cut.webp'
import { QRCodeSVG } from 'qrcode.react'
import { clock, day, format, length, plural, rupees, todayIso } from '@/lib/format'
import type { DoorEvent, Invoice, Member, Payment, Plan, Renewal, Slip } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import Brand, { Mark } from '@/components/Brand'
import ChangePassword from '@/components/ChangePassword'
import OnThisPhone from '@/components/OnThisPhone'
import ThemeButton from '@/components/ThemeButton'
import { MyTickets } from '@/components/Tickets'
import { Loading, StatusTag } from '@/components/ui'

const metals = ['silver', 'gold', 'platinum']
const metalOf = (plan: string) => metals.find((m) => plan.toLowerCase().includes(m)) ?? 'iron'
const daysBetween = (a: string, b: string) => Math.round((Date.parse(b) - Date.parse(a)) / 86_400_000)
function greeting() {
  const hour = Number(new Date().toLocaleString('en-GB', { hour: 'numeric', hour12: false, timeZone: 'Asia/Colombo' }))
  return hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'
}
import MyPrograms from './MyPrograms'
import Pay from './Pay'

export interface PortalData {
  gym: string; phone: string; features: string[]; member: Member; qr: string | null; opens_door: boolean; bank_details: string
  bill: Invoice | null; payer: string | null; group: string[]; plans: Plan[]; renewal: Renewal | null; slip: Slip | null
  payments: Payment[]; visits: DoorEvent[]; month_visits: number
}
const tabs: { to: string; label: string; icon: LucideIcon; needs?: string[] }[] = [
  { to: '', label: 'My pass', icon: QrCode },
  { to: 'pay', label: 'Pay', icon: CreditCard, needs: ['payments', 'renew'] },
  { to: 'workout', label: 'Workout', icon: Dumbbell, needs: ['workouts'] },
  { to: 'meals', label: 'Meals', icon: Utensils, needs: ['meals'] },
  { to: 'help', label: 'Help', icon: LifeBuoy, needs: ['tickets'] },
]

export default function MemberPortal() {
  const { logout } = useApp()
  const go = useNavigate()
  // Checks every 5 seconds, so the new QR code appears while the member is still at the desk.
  const { data: d, error, reload } = useLoad<PortalData>('/portal', 5000)
  useEffect(() => { document.title = 'My membership, Muscle Beast Gym' }, [])
  const has = (needs?: string[]) => !needs || needs.some((n) => d!.features.includes(n))
  const shown = d ? tabs.filter((t) => has(t.needs)) : []
  return (
    <div className="gm member">
      <header className="bar">
        <Brand to="/member" note="My membership" />
        <div><ThemeButton /><button className="icon-btn" aria-label="Log out" title="Log out" onClick={() => logout().then(() => go('/'))}><LogOut size={18} /></button></div>
      </header>
      {shown.length > 1 && <nav className="tab-bar" aria-label="Main">{shown.map(({ to, label, icon: Icon }) => <NavLink key={to} to={to ? `/member/${to}` : '/member'} end={!to}><Icon size={20} />{label}</NavLink>)}</nav>}
      <main className="narrow">
        {!d ? <Loading error={error} /> : (
          <Routes>
            <Route index element={<Pass d={d} />} />
            {has(['payments', 'renew']) && <Route path="pay" element={<Pay d={d} reload={reload} />} />}
            {has(['workouts']) && <Route path="workout" element={<MyPrograms key="workout" kind="workout" />} />}
            {has(['meals']) && <Route path="meals" element={<MyPrograms key="meal" kind="meal" />} />}
            {has(['tickets']) && <Route path="help" element={<MyTickets />} />}
            <Route path="*" element={<Navigate to="/member" replace />} />
          </Routes>
        )}
      </main>
    </div>
  )
}

function Pass({ d }: { d: PortalData }) {
  const [password, setPassword] = useState(false)
  const m = d.member
  const until = m.expires_on && day(m.expires_on)
  const left = m.expires_on ? daysBetween(todayIso(), m.expires_on) + 1 : 0
  const pays = d.payer ? `${d.payer} pays for your plan.` : d.features.includes('renew') ? 'Pay at reception, or send a bank slip under Pay.' : 'Pay at reception.'
  const show = d.qr ? 'Show this at the door' : 'You can come in'
  const text = {
    active: [show, `Paid until ${until}.`],
    expiring: [show, `Your plan ends on ${until}. ${pays}`],
    expired: d.opens_door
      ? ['Please pay soon', `Your plan ended on ${until}. The door opens for a few more days only. ${pays}`]
      : ['Pay to come in again', `Your plan ended on ${until}. ${pays}`],
    pending: ['Pay at reception to start', d.payer ? pays : `${m.plan}, ${length(m.months)} is ${rupees(d.bill?.left ?? m.price)}. Once you pay, ${d.qr ? 'your QR code opens the door' : 'you can come in'}.`],
    blocked: ['Please see reception', 'Your membership is on hold.'],
    rejected: ['Please see reception', 'Your registration was not approved.'],
  }[m.status]
  const length_ = Math.max(m.months * 30, 1)
  const visits = d.features.includes('attendance')
  return (
    <>
      <section className="hello">
        <img src={hero} alt="" />
        <p>{greeting()},</p>
        <h1>{m.name.split(' ')[0]}</h1>
      </section>

      <div className="pass-main">
      <section className={`mcard ${metalOf(m.plan)}${d.opens_door ? '' : ' off'}`} aria-label="Your membership card">
        <div className="mcard-top"><Mark /><span>Muscle Beast Gym</span><StatusTag status={m.status} /></div>
        <p className="mcard-plan">{m.plan}</p>
        <dl>
          <div><dt>Member</dt><dd>{m.name}</dd></div>
          <div><dt>Paid until</dt><dd>{until ?? 'Not paid yet'}</dd></div>
          <div><dt>Branch</dt><dd>{m.branch}</dd></div>
          <div><dt>Number</dt><dd>{String(m.id).padStart(5, '0')}</dd></div>
        </dl>
        {m.expires_on && left > 0 && <div className="mcard-time" title={`${plural(left, 'day')} left`}><i style={{ width: `${Math.min(100, (left / length_) * 100)}%` }} /></div>}
      </section>

      <section className={d.opens_door ? 'card pass' : 'card pass off'}>
        <div><h2>{text[0]}</h2><p className="quiet">{text[1]}</p></div>
        {d.qr && <div className="code"><QRCodeSVG value={d.qr} size={232} level="M" title={d.opens_door ? 'Your QR code' : 'Your QR code. It does not open the door yet'} /></div>}
        {d.opens_door && d.qr && <p className="quiet small">This code is only for you. It changes every time you pay.</p>}
        {!d.opens_door && d.phone && <a className="btn main" href={`tel:${d.phone.replace(/\s/g, '')}`}>Call {d.phone}</a>}
      </section>
      </div>

      <div className="pass-side">

      <div className="mstats">
        <div className="card"><Hourglass size={18} /><b>{m.expires_on ? Math.max(left, 0) : '–'}</b><span>{left === 1 ? 'Day left' : 'Days left'}</span></div>
        {visits && <div className="card"><CalendarCheck size={18} /><b>{d.month_visits}</b><span>Visits in {format(todayIso(), { month: 'long' })}</span></div>}
      </div>

      <OnThisPhone />
      {d.group.length > 0 && <section className="card pad"><h2>You also pay for</h2><ul className="lines">{d.group.map((n) => <li key={n}>{n}</li>)}</ul></section>}
      {visits && (
        <section className="card pad">
          <h2>Your last visits</h2>
          {d.visits.length ? <ul className="lines">{d.visits.map((v) => <li key={v.id}><span>{format(v.at, { weekday: 'long', day: 'numeric', month: 'short' })}</span><span className="quiet">{clock(v.at)}</span></li>)}</ul> : <p className="quiet">Your visits appear here after you come in.</p>}
        </section>
      )}
      <div><button className="btn small" onClick={() => setPassword(true)}>Change password</button></div>
      </div>
      {password && <ChangePassword onClose={() => setPassword(false)} />}
    </>
  )
}
