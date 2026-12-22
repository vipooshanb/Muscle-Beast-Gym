import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useApp } from '@/context/AppContext'
import Brand from '@/components/Brand'

const links = [['Training', '#training'], ['Plans', '#plans'], ['Results', '#results'], ['Find us', '#find-us']]

export default function Nav() {
  const { me, base, logout } = useApp()
  const [open, setOpen] = useState(false)
  const [moved, setMoved] = useState(false)
  useEffect(() => {
    const look = () => setMoved(scrollY > 40)
    look()
    addEventListener('scroll', look, { passive: true })
    return () => removeEventListener('scroll', look)
  }, [])
  return (
    <header className={`nav${moved || open ? ' solid' : ''}${open ? ' open' : ''}`} onKeyDown={(e) => e.key === 'Escape' && setOpen(false)}>
      <div className="wrap">
        <Brand />
        <nav id="menu" aria-label="Main">
          {links.map(([label, to]) => <a key={to} href={to} onClick={() => setOpen(false)}>{label}</a>)}
        </nav>
        <div className="nav-end">
          {me
            ? <><button className="plain" onClick={logout}>Log out</button><Link className="btn gold small" to={base}>{me.role === 'member' ? 'My membership' : 'Open portal'}</Link></>
            : <><Link className="plain log-in" to="/login">Log in</Link><Link className="btn gold small" to="/register">Register now</Link></>}
        </div>
        <button className="nav-toggle" aria-expanded={open} aria-controls="menu" onClick={() => setOpen(!open)}>{open ? 'Close' : 'Menu'}</button>
      </div>
    </header>
  )
}
