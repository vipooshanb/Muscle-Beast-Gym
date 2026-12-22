import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link, Navigate, NavLink, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { ArrowUpRight, Bell, BellOff, BellRing, CalendarDays, ChevronDown, ChevronRight, Download, Globe, KeyRound, LogOut, Menu, Search } from 'lucide-react'
import { useInstall, usePush } from '@/lib/phone'
import { format, todayIso } from '@/lib/format'
import type { Member, Page, Todo } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import { TodoContext } from '@/hooks/useTodo'
import Brand from '@/components/Brand'
import ChangePassword from '@/components/ChangePassword'
import ThemeButton from '@/components/ThemeButton'
import Tickets from '@/components/Tickets'
import { initials, StatusTag } from '@/components/ui'
import { business, workspace, type PageInfo } from './pages'
import Overview from './pages/Overview'
import Members from './pages/Members'
import Plans from './pages/Plans'
import Payments from './pages/Payments'
import Attendance from './pages/Attendance'
import Door from './pages/Door'
import Reports from './pages/Reports'
import Expenses from './pages/Expenses'
import Programs from './pages/Programs'
import Staff from './pages/Staff'
import Settings from './pages/Settings'

const views: Record<string, ReactNode> = {
  '': <Overview />, members: <Members />, plans: <Plans />, payments: <Payments />, attendance: <Attendance />, access: <Door />,
  workouts: <Programs key="workout" kind="workout" />, meals: <Programs key="meal" kind="meal" />, tickets: <Tickets />,
  reports: <Reports />, expenses: <Expenses />, staff: <Staff />, settings: <Settings />,
}

function SearchBox({ pages }: { pages: PageInfo[] }) {
  const [q, setQ] = useState('')
  const [found, setFound] = useState('')
  const input = useRef<HTMLInputElement>(null)
  useEffect(() => { const t = setTimeout(() => setFound(q.trim()), 200); return () => clearTimeout(t) }, [q])
  useEffect(() => {
    const key = (e: KeyboardEvent) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); input.current?.focus() } }
    document.addEventListener('keydown', key)
    return () => document.removeEventListener('keydown', key)
  }, [])
  return (
    <div className="search" onKeyDown={(e) => e.key === 'Escape' && setQ('')}
      onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setQ('') }}>
      <Search size={17} />
      <input ref={input} type="search" aria-label="Search members and pages" placeholder="Search members, pages" value={q} onChange={(e) => setQ(e.target.value)} />
      <kbd>{/Mac|iPhone|iPad/.test(navigator.userAgent) ? '⌘ K' : 'Ctrl K'}</kbd>
      {q.trim() && found && <Results q={found} pages={pages} done={() => setQ('')} />}
    </div>
  )
}

function Results({ q, pages, done }: { q: string; pages: PageInfo[]; done: () => void }) {
  const { base, can } = useApp()
  const people = can('members')
  const { data } = useLoad<Page<Member>>(people ? `/members?size=6&q=${encodeURIComponent(q)}` : null)
  const match = pages.filter((p) => p.label.toLowerCase().includes(q.toLowerCase()))
  return (
    <div className="found">
      {match.map((p) => <Link key={p.to} to={`${base}/${p.to}`} onClick={done}>{p.label}<span className="quiet">Page</span></Link>)}
      {data?.items.map((m) => <Link key={m.id} to={`${base}/members?member=${m.id}`} onClick={done}>{m.name}<StatusTag status={m.status} /></Link>)}
      {(data || !people) && !data?.items.length && !match.length && <p className="quiet">Nothing found for “{q}”.</p>}
    </div>
  )
}

/** A button that opens a small list under it. Escape or a click elsewhere closes it. */
function Drop({ label, className, button, children }: { label: string; className: string; button: ReactNode; children: ReactNode }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="drop" onKeyDown={(e) => e.key === 'Escape' && setOpen(false)} onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false) }}>
      <button className={className} aria-expanded={open} aria-label={label} onClick={() => setOpen(!open)}>{button}</button>
      {open && <div className="drop-list" onClick={() => setOpen(false)}>{children}</div>}
    </div>
  )
}

const bells: [keyof Todo, string, string, string][] = [
  ['registrations', 'New registration', 'New registrations', 'members?status=pending'],
  ['renewals', 'Renewal request', 'Renewal requests', 'payments?tab=renewals'],
  ['slips', 'Payment slip to check', 'Payment slips to check', 'payments?tab=slips'],
  ['tickets', 'Open ticket', 'Open tickets', 'tickets'],
]

function BellList({ todo }: { todo: Todo | null }) {
  const { base } = useApp()
  const items = bells.filter(([key]) => todo?.[key])
  const count = items.reduce((a, [key]) => a + todo![key], 0)
  return (
    <Drop label={`Waiting for you: ${count}`} className="bell" button={<><Bell size={19} />{count > 0 && <i />}</>}>
      {items.map(([key, one, many, to]) => <Link key={key} to={`${base}/${to}`}>{todo![key] === 1 ? one : many}<b>{todo![key]}</b></Link>)}
      {!items.length && <p className="quiet">Nothing is waiting for you.</p>}
    </Drop>
  )
}

/** In the top bar, and on small screens in the menu instead. */
function BranchPick() {
  const { me, branch, chooseBranch } = useApp()
  if (me!.branches.length < 2) return null
  return (
    <select className="pick branch-pick" aria-label="Branch" value={branch ?? ''} onChange={(e) => chooseBranch(Number(e.target.value) || null)}>
      <option value="">All branches</option>{me!.branches.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
    </select>
  )
}

export default function StaffPortal() {
  const { branch } = useApp()
  // Keyed by branch, so switching starts every page fresh.
  return <Frame key={branch} />
}

function Frame() {
  const { me, base, can, logout, reloadMe } = useApp()
  const { data: todo, reload } = useLoad<Todo>('/todo', 15000)
  const [menu, setMenu] = useState(false)
  const [password, setPassword] = useState(false)
  const { pathname } = useLocation()
  const go = useNavigate()
  const owner = me!.role === 'owner'
  const app = useInstall()
  const push = usePush()
  useEffect(() => { if (push.error) alert(push.error) }, [push.error])

  const [at, setAt] = useState(pathname)
  if (at !== pathname) { setAt(pathname); setMenu(false) }
  useEffect(() => { document.title = `Muscle Beast Gym, ${owner ? 'admin' : 'reception'}` }, [owner])
  // The owner may change what reception can use while they are logged in.
  useEffect(() => { const t = setInterval(reloadMe, 8000); return () => clearInterval(t) }, [reloadMe])

  const allowed = (p: PageInfo) => owner || (!p.owner && (!p.needs || can(...p.needs)))
  const groups = [['Workspace', workspace.filter(allowed)], ['Business', business.filter(allowed)]] as [string, PageInfo[]][]
  const pages = groups.flatMap(([, list]) => list)
  const now = pathname.slice(base.length + 1).split('/')[0]
  const here = pages.find((p) => p.to === now)
  const group = groups.find(([, list]) => list.includes(here!))?.[0]
  const counts: Record<string, number> = todo ? { members: todo.registrations, payments: todo.renewals + todo.slips, tickets: todo.tickets } : {}

  return (
    <TodoContext.Provider value={{ todo, changed: reload }}>
      <div className="gm shell">
        <aside className={menu ? 'side open' : 'side'}>
          <Brand to={base} note={owner ? 'Admin portal' : 'Reception'} />
          <BranchPick />
          <nav aria-label="Main">
            {groups.map(([name, list]) => list.length > 0 && <div key={name}>
              <h2>{name}</h2>
              {list.map(({ to, label, icon: Icon }) => (
                <NavLink key={to} to={to ? `${base}/${to}` : base} end={!to}><Icon size={18} />{label}{!!counts[to] && <span className="count" title="Waiting for you">{counts[to]}</span>}</NavLink>
              ))}
            </div>)}
          </nav>
          <div className="side-foot"><Link to="/"><Globe size={18} />Gym website<ArrowUpRight size={16} /></Link></div>
        </aside>
        {password && <ChangePassword onClose={() => setPassword(false)} />}
        <div className="main" onClick={() => menu && setMenu(false)}>
          <header className="top">
            <button className="menu-btn" aria-label="Open menu" onClick={(e) => { e.stopPropagation(); setMenu(true) }}><Menu size={20} /></button>
            <SearchBox pages={pages} />
            <div className="top-end">
              <BranchPick />
              <span className="top-date"><CalendarDays size={17} />{format(todayIso(), { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })}</span>
              <ThemeButton />
              <BellList todo={todo} />
              <Drop label="Your account" className="who" button={<><span className="face">{initials(me!.name)}</span><span className="who-name"><b>{me!.name}</b><small>{owner ? 'Owner' : me!.branches[0]?.name ?? 'Reception'}</small></span><ChevronDown size={16} /></>}>
                {app.how === 'button' && <button onClick={app.install}><Download size={17} />Install the app</button>}
                {push.now === 'off' && <button onClick={push.turnOn}><BellRing size={17} />Turn on notifications</button>}
                {push.now === 'on' && <button onClick={push.turnOff}><BellOff size={17} />Turn off notifications</button>}
                <button onClick={() => setPassword(true)}><KeyRound size={17} />Change password</button>
                <button onClick={() => logout().then(() => go('/login'))}><LogOut size={17} />Log out</button>
              </Drop>
            </div>
          </header>
          <main className="page">
            {here && <p className="crumbs">{group}<ChevronRight size={14} /><b>{here.label}</b></p>}
            <Routes>
              {pages.map((p) => (p.to ? <Route key={p.to} path={p.to} element={views[p.to]} /> : <Route key="home" index element={views['']} />))}
              <Route path="*" element={<Navigate to={base} replace />} />
            </Routes>
          </main>
        </div>
      </div>
    </TodoContext.Provider>
  )
}
