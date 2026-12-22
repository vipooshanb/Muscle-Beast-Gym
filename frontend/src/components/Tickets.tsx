import { useState, type FormEvent } from 'react'
import { CircleCheck, MessageSquare, Plus, Ticket as TicketIcon } from 'lucide-react'
import { api } from '@/lib/api'
import { clock, day } from '@/lib/format'
import type { Ticket, TicketDetail } from '@/types/api'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { useTodoChanged } from '@/hooks/useTodo'
import { useTyped } from '@/hooks/useTyped'
import Pager from './Pager'
import { Dialog, ErrorText, Field, formData, Head, Loading, Stats } from './ui'

const SIZE = 50
const topics = ['Membership', 'Payments', 'Training', 'Door', 'Equipment', 'Other']
interface List { open: number; closed: number; total: number; items: Ticket[] }

function state(t: Ticket, staff: boolean) {
  if (t.status === 'closed') return ['Closed', '']
  if (t.answered) return ['Answered', 'good']
  return [staff ? 'Needs an answer' : 'Waiting for an answer', 'warn']
}
const StateTag = ({ t, staff }: { t: Ticket; staff: boolean }) => <span className={`tag ${state(t, staff)[1]}`}>{state(t, staff)[0]}</span>

/** Admin and reception: every ticket. */
export default function Tickets() {
  const [text, setText] = useState('')
  const [status, setStatus] = useState('all')
  const [page, setPage] = useState(1)
  const [open, setOpen] = useState<number | null>(null)
  const [adding, setAdding] = useState(false)
  const q = useTyped(text)
  const changed = useTodoChanged()
  const { data, error, reload } = useLoad<List>(`/tickets?status=${status}&page=${page}&size=${SIZE}&q=${encodeURIComponent(q)}`, 15000)
  const refresh = () => { reload(); changed() }
  return (
    <>
      <Head title="Support Tickets" text="Questions from members, and notes for your team."><button className="btn main" onClick={() => setAdding(true)}><Plus size={18} />New ticket</button></Head>
      {!data ? <Loading error={error} /> : <>
        <Stats items={[
          { label: 'Total', value: data.open + data.closed, note: 'All tickets', icon: TicketIcon },
          { label: 'Open', value: data.open, note: 'Not solved yet', icon: MessageSquare, tone: 'violet' },
          { label: 'Closed', value: data.closed, note: 'Solved', icon: CircleCheck, tone: 'green' },
        ]} />
        <div className="filters">
          <Field label="Find"><input type="search" placeholder="Subject, topic or name" value={text} onChange={(e) => { setText(e.target.value); setPage(1) }} /></Field>
          <Field label="Status"><select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1) }}><option value="all">All</option><option value="open">Open</option><option value="closed">Closed</option></select></Field>
        </div>
        <section className="card scroll">
          {data.items.length ? <table>
            <thead><tr><th>Subject</th><th>From</th><th>Topic</th><th>Status</th><th>Last change</th></tr></thead>
            <tbody>{data.items.map((t) => (
              <tr key={t.id}><td><button className="person" onClick={() => setOpen(t.id)}>{t.subject}</button></td><td>{t.created_by}{!t.member_id && <span className="quiet"> (staff)</span>}</td><td>{t.category}</td><td><StateTag t={t} staff /></td><td>{day(t.updated_at)}, {clock(t.updated_at)}</td></tr>
            ))}</tbody>
          </table> : <p className="empty">{text || status !== 'all' ? 'No tickets match.' : 'No tickets yet. Members can send a question from their portal.'}</p>}
        </section>
        <Pager page={page} size={SIZE} total={data.total} go={setPage} />
      </>}
      {adding && <NewTicket path="/tickets" onClose={() => setAdding(false)} onDone={(id) => { setAdding(false); refresh(); setOpen(id) }} />}
      {open && <Conversation key={open} path={`/tickets/${open}`} staff onClose={() => setOpen(null)} onChange={refresh} />}
    </>
  )
}

/** Member portal: only their own. */
export function MyTickets() {
  const [open, setOpen] = useState<number | null>(null)
  const [adding, setAdding] = useState(false)
  const { data, error, reload } = useLoad<List>('/portal/tickets', 15000)
  return (
    <>
      <section className="card pad form">
        <div><h1>Help</h1><p className="quiet">Send a question to the gym. The answer comes here.</p></div>
        <div><button className="btn main" onClick={() => setAdding(true)}><Plus size={18} />Ask a question</button></div>
      </section>
      {!data ? <Loading error={error} /> : data.items.length > 0 && (
        <section className="card pad"><ul className="lines">{data.items.map((t) => (
          <li key={t.id}><span><button className="person" onClick={() => setOpen(t.id)}>{t.subject}</button><br /><span className="quiet">{day(t.updated_at)}</span></span><StateTag t={t} staff={false} /></li>
        ))}</ul></section>
      )}
      {adding && <NewTicket path="/portal/tickets" onClose={() => setAdding(false)} onDone={(id) => { setAdding(false); reload(); setOpen(id) }} />}
      {open && <Conversation key={open} path={`/portal/tickets/${open}`} staff={false} onClose={() => setOpen(null)} onChange={reload} />}
    </>
  )
}

function NewTicket({ path, onClose, onDone }: { path: string; onClose: () => void; onDone: (id: number) => void }) {
  const { busy, error, save } = useSave()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const body = formData(e.currentTarget)
    save(async () => onDone((await api<{ id: number }>(path, { body })).id))
  }
  return (
    <Dialog title="New ticket" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field label="Subject"><input name="subject" maxLength={120} required autoFocus /></Field>
        <Field label="Topic"><select name="category">{topics.map((c) => <option key={c}>{c}</option>)}</select></Field>
        <Field label="Your message"><textarea name="text" maxLength={4000} required /></Field>
        <ErrorText>{error}</ErrorText>
        <button className="btn main" disabled={busy}>Send ticket</button>
      </form>
    </Dialog>
  )
}

function Conversation({ path, staff, onClose, onChange }: { path: string; staff: boolean; onClose: () => void; onChange: () => void }) {
  const { data: t, error: loadError, reload } = useLoad<TicketDetail>(path, 10000)
  const { busy, error, save } = useSave()
  const [text, setText] = useState('')
  const send = (what: string, body: unknown) => save(async () => { await api(`${path}/${what}`, { body }); setText(''); reload(); onChange() })
  return (
    <Dialog title={t?.subject ?? 'Ticket'} kind="panel" onClose={onClose}>
      {!t ? <p className="quiet">{loadError || 'Loading'}</p> : <>
        <div className="row"><span className="quiet">{t.category}</span><StateTag t={t} staff={staff} /></div>
        <ul className="talk">{t.messages.map((m) => <li key={m.id} className={m.from_staff === staff ? 'mine' : ''}><small>{m.author}, {day(m.at)}, {clock(m.at)}</small><p className="keep">{m.text}</p></li>)}</ul>
        <ErrorText>{error}</ErrorText>
        {t.status === 'open' ? (
          <form className="form block" onSubmit={(e) => { e.preventDefault(); send('reply', { text }) }}>
            <Field label="Your message"><textarea value={text} onChange={(e) => setText(e.target.value)} maxLength={4000} required /></Field>
            <div className="row"><button className="btn main" disabled={busy}>Send message</button>{staff && <button type="button" className="btn" disabled={busy} onClick={() => send('state', { open: false })}>Close ticket</button>}</div>
          </form>
        ) : staff ? <div><button className="btn" disabled={busy} onClick={() => send('state', { open: true })}>Open again</button></div> : <p className="quiet">This question is closed.</p>}
      </>}
    </Dialog>
  )
}
