import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Camera, CameraOff, QrCode } from 'lucide-react'
import jsQR from 'jsqr'
import { api } from '@/lib/api'
import { clock, day } from '@/lib/format'
import type { DoorEvent } from '@/types/api'
import { useApp } from '@/context/AppContext'
import { useLoad } from '@/hooks/useLoad'
import { useSave } from '@/hooks/useSave'
import MemberPicker from '@/components/MemberPicker'
import { ErrorText, Field, formData, Head, Visitor } from '@/components/ui'
import { methods } from './Attendance'

function CameraScanner({ onCode }: { onCode: (code: string) => void }) {
  const video = useRef<HTMLVideoElement>(null)
  const [on, setOn] = useState(false)
  const [problem, setProblem] = useState('')
  useEffect(() => {
    if (!on) return
    let stream: MediaStream | undefined, timer = 0, stopped = false, last = '', lastAt = 0
    const canvas = document.createElement('canvas')
    const look = () => {
      const v = video.current
      if (v?.videoWidth) {
        canvas.width = 480
        canvas.height = (480 * v.videoHeight) / v.videoWidth
        const c = canvas.getContext('2d', { willReadFrequently: true })!
        c.drawImage(v, 0, 0, canvas.width, canvas.height)
        const code = jsQR(c.getImageData(0, 0, canvas.width, canvas.height).data, canvas.width, canvas.height)?.data
        // One code held in front of the camera counts once.
        if (code && (code !== last || Date.now() - lastAt > 5000)) { last = code; onCode(code) }
        if (code) lastAt = Date.now()
      }
      timer = window.setTimeout(look, 200)
    }
    if (!navigator.mediaDevices) { setProblem('The camera needs https or localhost.'); setOn(false); return }
    navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } }).then((s) => {
      if (stopped) return s.getTracks().forEach((t) => t.stop())
      stream = s
      video.current!.srcObject = s
      look()
    }, () => { setProblem('The camera did not start. Allow it in the browser, or type the code below.'); setOn(false) })
    return () => { stopped = true; clearTimeout(timer); stream?.getTracks().forEach((t) => t.stop()) }
  }, [on, onCode])
  return (
    <>
      <div className="cam">{on ? <video ref={video} autoPlay muted playsInline /> : <QrCode size={64} strokeWidth={1.25} />}</div>
      <ErrorText>{problem}</ErrorText>
      <button className="btn" onClick={() => { setProblem(''); setOn(!on) }}>{on ? <><CameraOff size={17} />Stop camera</> : <><Camera size={17} />Start camera</>}</button>
    </>
  )
}

export default function Door() {
  const { me, base, branch, can } = useApp()
  const go = useNavigate()
  // Asks again every 3 seconds, so scans from the device at the door show up too.
  const { data, error, reload } = useLoad<DoorEvent[]>('/door/events?limit=25', 3000)
  const { busy, error: failed, save } = useSave()
  const last = data?.[0]
  const here = me!.branches.find((b) => b.id === branch) ?? me!.branches[0]

  const check = useCallback((method: string, code: string) => save(async () => {
    await api('/door/check-in', { body: { method, code } })
    reload()
  }), [reload, save])
  const onCode = useCallback((code: string) => { check('qr', code) }, [check])

  function typed(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    check('qr', formData(e.currentTarget).code)
    e.currentTarget.reset()
  }

  return (
    <>
      <Head title="QR Access" text={`Checking people in at ${here.name}`} />
      <ErrorText>{failed || error}</ErrorText>
      <div aria-live="assertive">
        {last ? (
          <section className={`answer ${last.granted ? 'yes' : 'no'}`}>
            <h2>{!last.granted ? 'Stop' : last.direction === 'in' ? 'Come in' : 'Goodbye'}{last.name && `, ${last.name}`}</h2>
            <p>{!last.granted ? `${last.reason}.` : last.staff ? 'Staff.' : last.direction === 'out' ? 'Checked out.' : `Paid until ${last.expires_on && day(last.expires_on)}. ${last.plan}.`}</p>
            <p>{methods[last.method]}, {clock(last.at)}</p>
            {!last.granted && last.member_id && can('members') && <button className="btn" onClick={() => go(`${base}/members?member=${last.member_id}`)}>{/payment/i.test(last.reason) ? 'Take payment' : 'Open member'}</button>}
          </section>
        ) : <section className="answer"><h2>Ready</h2><p>Scan a QR code or a finger to start.</p></section>}
      </div>

      <div className="grid-2">
        <section className="card pad form">
          <h2>QR code</h2>
          <CameraScanner onCode={onCode} />
          <form className="form" onSubmit={typed}>
            <Field label="Or use a USB scanner" hint="Click here, then scan. The scanner types the code for you."><input name="code" autoComplete="off" required /></Field>
          </form>
        </section>
        <div className="form" style={{ alignContent: 'start', gap: '1.5rem' }}>
            <section className="card pad form">
              <h2>Try a fingerprint</h2>
              <p className="quiet">The reader at the door does this by itself. Use this to test a member’s number.</p>
              <MemberPicker label="Whose finger?" fingers busy={busy} onPick={(m) => check('finger', String(m.finger_no))} />
            </section>
          <section className="card pad form">
            <h2>No phone, no fingerprint</h2>
            <MemberPicker label="Let in by name" hint="Payment is still checked." busy={busy} onPick={(m) => check('desk', String(m.id))} />
          </section>
        </div>
      </div>

      <section className="card">
        <div className="card-head"><div><h2>Last tries at the door</h2></div></div>
        <div className="scroll">
          <table>
            <thead><tr><th>Person</th><th>Time</th><th>Used</th><th>Result</th><th>Branch</th></tr></thead>
            <tbody>{data?.map((e) => (
              <tr key={e.id}>
                <td><Visitor e={e} /></td>
                <td>{day(e.at)}, {clock(e.at)}</td><td>{methods[e.method]}</td>
                <td><span className={`tag ${e.granted ? 'good' : 'bad'}`}>{!e.granted ? e.reason : e.direction === 'in' ? 'Came in' : 'Went out'}</span></td><td>{e.branch}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </section>
    </>
  )
}
