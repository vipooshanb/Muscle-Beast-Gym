import { Link } from 'react-router-dom'

/** A loaded barbell that reads as an M. */
export function Mark() {
  return (
    <svg className="brand-mark" viewBox="0 0 48 48" aria-hidden="true">
      <g fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
        <path d="M7 20v8M13 15v18M41 20v8M35 15v18M19 32V16l5 8 5-8v16" />
      </g>
    </svg>
  )
}

export default function Brand({ to = '/', note }: { to?: string; note?: string }) {
  return (
    <Link className="brand" to={to} aria-label="Muscle Beast Gym, home">
      <Mark /><span><b>Muscle Beast</b><small>{note ?? 'Gym'}</small></span>
    </Link>
  )
}
