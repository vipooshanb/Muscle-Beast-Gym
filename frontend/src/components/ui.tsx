import { useEffect, useRef, type ReactNode } from 'react'
import { X, type LucideIcon } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import '@fontsource-variable/inter'
import '@fontsource-variable/manrope'
import '@/styles/dashboard.css'
import { useApp } from '@/context/AppContext'
import type { DoorEvent, Invoice, Member, Status } from '@/types/api'

export const initials = (name: string) => name.split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase()

const labels: Record<Status, [string, string]> = {
  active: ['Active', 'good'], expiring: ['Expiring soon', 'warn'], expired: ['Expired', 'bad'],
  pending: ['Not paid yet', 'warn'], blocked: ['Blocked', 'bad'], rejected: ['Rejected', ''],
}
export const StatusTag = ({ status }: { status: Status }) => <span className={`tag ${labels[status][1]}`}>{labels[status][0]}</span>

const billLabels: Record<Invoice['status'], [string, string]> = {
  due: ['To pay', 'warn'], part: ['Part paid', 'warn'], overdue: ['Overdue', 'bad'], paid: ['Paid', 'good'], cancelled: ['Cancelled', ''],
}
export const BillTag = ({ status }: { status: Invoice['status'] }) => <span className={`tag ${billLabels[status][1]}`}>{billLabels[status][0]}</span>

export function Tabs<T extends string>({ tabs, now, go }: { tabs: [T, string, number?][]; now: T; go: (key: T) => void }) {
  return <div className="tabs">{tabs.map(([key, label, count]) => <button key={key} aria-pressed={now === key} onClick={() => go(key)}>{label}{!!count && <span className="count">{count}</span>}</button>)}</div>
}

export interface StatItem { label: string; value: string | number; note: string; icon: LucideIcon; tone?: 'green' | 'red' | 'violet'; to?: string }
export function Stats({ items }: { items: StatItem[] }) {
  return (
    <div className="stats">{items.map(({ label, value, note, icon: Icon, tone = '', to }) => {
      const inside = <><span><i className={`tile ${tone}`}><Icon size={18} /></i>{label}</span><b className="num">{value}</b><small>{note}</small></>
      return to ? <Link className="card stat" key={label} to={to}>{inside}</Link> : <div className="card stat" key={label}>{inside}</div>
    })}</div>
  )
}

/** Someone at the door: a member, a member of staff, or nobody we know. */
export function Visitor({ e }: { e: DoorEvent }) {
  if (e.member_id) return <Person id={e.member_id} name={e.name!} />
  if (!e.staff) return <span className="quiet">Unknown</span>
  return <span className="person"><span className="face">{initials(e.name!)}</span>{e.name} <span className="tag">Staff</span></span>
}

export function Dialog({ title, onClose, kind = '', children }: { title: string; onClose: () => void; kind?: string; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const d = ref.current!
    if (!d.open) d.showModal()
    return () => d.close()
  }, [])
  return (
    <dialog ref={ref} className={kind} aria-label={title} onCancel={(e) => { e.preventDefault(); onClose() }}
      onMouseDown={(e) => { if (e.target === ref.current) onClose() }}>
      <div className="dialog-head"><h2>{title}</h2><button className="icon-btn" onClick={onClose} aria-label="Close"><X size={18} /></button></div>
      <div className="dialog-body">{children}</div>
    </dialog>
  )
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return <label className="field"><span>{label}</span>{children}{hint && <small>{hint}</small>}</label>
}

export const ErrorText = ({ children }: { children: string }) => (children ? <p className="error" role="alert">{children}</p> : null)

export function Head({ title, text, children }: { title: string; text?: string; children?: ReactNode }) {
  return <div className="page-head"><div><h1>{title}</h1>{text && <p>{text}</p>}</div>{children && <div className="row">{children}</div>}</div>
}

export function Loading({ error }: { error: string }) {
  return <div className="card empty">{error ? <span className="error">{error}</span> : 'Loading'}</div>
}

export function Person({ id, name }: { id: number; name: string }) {
  const go = useNavigate()
  const { base, can } = useApp()
  const inside = <><span className="face">{initials(name)}</span>{name}</>
  if (!can('members')) return <span className="person">{inside}</span>
  return <button className="person" onClick={() => go(`${base}/members?member=${id}`)}>{inside}</button>
}

export const expiryText = (m: Member) => (m.status === 'expired' ? 'Ended' : 'Ends')
export const formData = (form: HTMLFormElement) => Object.fromEntries(new FormData(form)) as Record<string, string>
