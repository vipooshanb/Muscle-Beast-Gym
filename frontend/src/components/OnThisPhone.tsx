import { Bell, BellOff, Download, Share } from 'lucide-react'
import { useInstall, usePush } from '@/lib/phone'
import { ErrorText } from './ui'

/** The member portal's card: install the app, and notifications. */
export default function OnThisPhone() {
  const { how, install } = useInstall()
  const push = usePush()
  if (how === 'installed' && push.now === 'on') return null
  return (
    <section className="card pad phone-card">
      <h2>On this phone</h2>
      {how === 'button' && (
        <div className="phone-row"><span><b>Get the app</b><small>Open your pass from the home screen, like any app.</small></span>
          <button className="btn small main" onClick={install}><Download size={16} />Install</button></div>
      )}
      {how === 'ios' && (
        <div className="phone-row"><span><b>Get the app</b><small>In Safari, tap <Share size={14} aria-label="Share" /> Share, then “Add to Home Screen”.</small></span></div>
      )}
      <PushRow push={push} />
    </section>
  )
}

export function PushRow({ push }: { push: ReturnType<typeof usePush> }) {
  const words = {
    loading: '', unsupported: 'This browser cannot show notifications.', 'install-first': 'Add the app to your home screen first, then turn them on there.',
    off: 'Payments, renewals and answers from the gym.', on: 'They are on for this phone.', blocked: 'Blocked. Allow them in the phone’s settings for this app.',
  }[push.now]
  if (push.now === 'loading') return null
  return (
    <>
      <div className="phone-row">
        <span><b>Notifications</b><small>{words}</small></span>
        {push.now === 'off' && <button className="btn small main" onClick={push.turnOn}><Bell size={16} />Turn on</button>}
        {push.now === 'on' && <span className="row"><button className="btn small" onClick={push.test}>Send a test</button><button className="btn small" onClick={push.turnOff} aria-label="Turn off notifications"><BellOff size={16} /></button></span>}
      </div>
      <ErrorText>{push.error}</ErrorText>
    </>
  )
}
