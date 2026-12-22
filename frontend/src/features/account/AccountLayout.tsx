import { useEffect, type InputHTMLAttributes, type ReactNode } from 'react'
import '@fontsource-variable/archivo/wdth.css'
import '@/features/website/site.css'
import Brand from '@/components/Brand'
import { photo } from '@/features/website/content'

export default function AccountLayout({ title, children }: { title: string; children: ReactNode }) {
  useEffect(() => { document.title = `${title}, Muscle Beast Gym` }, [title])
  return (
    <div className="site account">
      <div className="account-photo"><img src={photo('bodybuilding')} alt="" /></div>
      <main className="account-main">
        <Brand />
        <div className="account-body"><h1>{title}</h1>{children}</div>
      </main>
    </div>
  )
}

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> { id: string; label: string; hint?: string; error?: string }
export function Field({ label, hint, error, id, ...input }: FieldProps) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input id={id} name={id} aria-invalid={!!error} aria-describedby={error || hint ? `${id}-help` : undefined} {...input} />
      {(error || hint) && <p id={`${id}-help`} className={error ? 'bad' : 'hint'}>{error || hint}</p>}
    </div>
  )
}

export type Errors = Record<string, string>
/** Shows the errors and moves to the first field that has one. Returns true when there are none. */
export function focusFirst(form: HTMLFormElement, errors: Errors) {
  const first = Object.keys(errors)[0]
  if (first) (form.elements.namedItem(first) as HTMLElement | null)?.focus()
  return !first
}
