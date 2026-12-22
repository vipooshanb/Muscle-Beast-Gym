import { useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '@/lib/api'
import { clock, day } from '@/lib/format'
import type { Branch } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import { Dialog, ErrorText, Field, formData, Head, Loading, Tabs } from '@/components/ui'

interface Feature { key: string; label: string; help: string; on: boolean }
type Portal = 'reception' | 'member'
interface Data {
  name: string; phone: string; email: string; grace_days: number; any_branch: boolean; bank_details: string
  branches: Branch[]; features: Record<Portal, Feature[]>; log: { id: number; who: string; what: string; at: string }[]
}
type Tab = 'access' | 'gym' | 'branches' | 'changes'
const tabs: [Tab, string][] = [['access', 'Portal access'], ['gym', 'Gym details'], ['branches', 'Branches'], ['changes', 'Latest changes']]

export default function Settings() {
  const [params, setParams] = useSearchParams()
  const tab = (params.get('tab') ?? 'access') as Tab
  const { data, error, reload } = useLoad<Data>('/settings')
  return (
    <>
      <Head title="Settings" text={tab === 'access' ? 'Choose what reception and members can use. A change works straight away.' : undefined} />
      <Tabs now={tab} go={(t) => setParams(t === 'access' ? {} : { tab: t })} tabs={tabs} />
      {!data ? <Loading error={error} /> : tab === 'gym' ? <GymDetails data={data} reload={reload} /> : tab === 'branches' ? <Branches list={data.branches} reload={reload} />
        : tab === 'changes' ? <Changes log={data.log} /> : (
          <div className="grid-2">
            <Switches portal="reception" title="Reception portal" text="What reception can open and do" list={data.features.reception} />
            <Switches portal="member" title="Member portal" text="What members see on their phone" list={data.features.member} />
          </div>
        )}
    </>
  )
}

function Switches({ portal, title, text, list }: { portal: Portal; title: string; text: string; list: Feature[] }) {
  const [on, setOn] = useState(() => Object.fromEntries(list.map((f) => [f.key, f.on])))
  const { error, save } = useSave()
  function flip(key: string) {
    const next = !on[key]
    const show = (v: boolean) => setOn((now) => ({ ...now, [key]: v }))
    show(next) // straight away, and back again if it was not saved
    save(async () => { try { await api('/settings/features', { method: 'PUT', body: { portal, key, on: next } }) } catch (e) { show(!next); throw e } })
  }
  return (
    <section className="card">
      <div className="card-head"><div><h2>{title}</h2><p>{text}</p></div></div>
      <ErrorText>{error}</ErrorText>
      <ul className="switches">{list.map((f) => (
        <li key={f.key}>
          <span><b id={`${portal}-${f.key}`}>{f.label}</b><small id={`${portal}-${f.key}-help`}>{f.help}</small></span>
          <button className="switch" role="switch" aria-checked={on[f.key]} aria-labelledby={`${portal}-${f.key}`} aria-describedby={`${portal}-${f.key}-help`} onClick={() => flip(f.key)}><i /></button>
        </li>
      ))}</ul>
    </section>
  )
}

function GymDetails({ data, reload }: { data: Data; reload: () => void }) {
  const { reloadSite } = useApp()
  const { busy, error, save } = useSave()
  const [saved, setSaved] = useState(false)
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = formData(e.currentTarget)
    const body = { ...f, grace_days: Number(f.grace_days), any_branch: f.any_branch === 'on' }
    save(async () => { setSaved(false); await api('/settings', { method: 'PUT', body }); await reloadSite(); reload(); setSaved(true) })
  }
  return (
    <form className="card pad form limit" onSubmit={submit}>
      <Field label="Gym name"><input name="name" defaultValue={data.name} required /></Field>
      <div className="two">
        <Field label="Phone"><input name="phone" type="tel" defaultValue={data.phone} /></Field>
        <Field label="Email"><input name="email" type="email" defaultValue={data.email} /></Field>
      </div>
      <Field label="Bank account for transfers" hint="Members see this in their portal when they have to pay."><textarea name="bank_details" defaultValue={data.bank_details} maxLength={300} placeholder={'Bank and branch\nAccount name\nAccount number'} /></Field>
      <Field label="Extra days after a plan ends" hint="0 means the door stays shut from the next day."><input name="grace_days" type="number" min={0} max={30} defaultValue={data.grace_days} required /></Field>
      <label className="check"><input name="any_branch" type="checkbox" defaultChecked={data.any_branch} />Members can use every branch</label>
      <ErrorText>{error}</ErrorText>
      <div className="row"><button className="btn main" disabled={busy}>Save changes</button>{saved && <span className="quiet" role="status">Changes saved</span>}</div>
    </form>
  )
}

function Branches({ list, reload }: { list: Branch[]; reload: () => void }) {
  const { reloadSite, reloadMe } = useApp()
  const [edit, setEdit] = useState<Branch | null>(null)
  const [keyFor, setKeyFor] = useState<Branch | null>(null)
  const { busy, error, save } = useSave()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const body = formData(e.currentTarget)
    save(async () => { await api(`/settings/branches/${edit!.id}`, { method: 'PUT', body }); setEdit(null); reload(); await Promise.all([reloadSite(), reloadMe()]) })
  }
  return (
    <section className="card scroll">
      <table>
        <thead><tr><th>Branch</th><th>Address</th><th><span className="sr">Actions</span></th></tr></thead>
        <tbody>{list.map((b) => <tr key={b.id}><td><b>{b.name}</b></td><td className="wrap">{b.address}</td><td className="right"><span className="actions"><button className="btn small" onClick={() => setEdit(b)}>Edit</button><button className="btn small" onClick={() => setKeyFor(b)}>New door key</button></span></td></tr>)}</tbody>
      </table>
      {edit && <Dialog title={`Edit ${edit.name}`} onClose={() => setEdit(null)}>
        <form className="form" onSubmit={submit}>
          <Field label="Name"><input name="name" defaultValue={edit.name} required maxLength={80} autoFocus /></Field>
          <Field label="Address"><input name="address" defaultValue={edit.address} maxLength={200} /></Field>
          <ErrorText>{error}</ErrorText>
          <button className="btn main" disabled={busy}>Save branch</button>
        </form>
      </Dialog>}
      {keyFor && <DoorKey branch={keyFor} onClose={() => setKeyFor(null)} />}
    </section>
  )
}

function DoorKey({ branch, onClose }: { branch: Branch; onClose: () => void }) {
  const { busy, error, save } = useSave()
  const [key, setKey] = useState('')
  const make = () => save(async () => setKey((await api<{ device_key: string }>(`/settings/branches/${branch.id}/device-key`, { method: 'POST' })).device_key))
  return (
    <Dialog title={`Door key for ${branch.name}`} onClose={onClose}>
      {key ? <><p>Put this key in the scanner or fingerprint reader. It is shown only now.</p><p className="secret"><code>{key}</code></p></>
        : <><p>The scanner at the door uses this key to talk to the system. A new key stops the old one, so the door does not open until the scanner has the new key.</p><ErrorText>{error}</ErrorText><div><button className="btn main" disabled={busy} onClick={make}>Make a new key</button></div></>}
    </Dialog>
  )
}

function Changes({ log }: { log: Data['log'] }) {
  if (!log.length) return <section className="card empty">Nothing yet.</section>
  return (
    <section className="card scroll"><table><thead><tr><th>What</th><th>Who</th><th>When</th></tr></thead>
      <tbody>{log.map((l) => <tr key={l.id}><td className="wrap">{l.what}</td><td>{l.who}</td><td>{day(l.at)}, {clock(l.at)}</td></tr>)}</tbody></table></section>
  )
}
