import { useState, type ChangeEvent } from 'react'
import { Download } from 'lucide-react'
import { Dialog, ErrorText, Field } from '@/components/ui'
import { useSave } from '@/hooks/useSave'
import { api } from '@/lib/api'
import { download } from '@/lib/download'

const example = 'name,phone,plan,months,paid_until,branch\nKasun Silva,0771234567,Gold,1,2027-01-31,Main Street\n'

export default function ImportMembers({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const { busy, error, save } = useSave()
  const [result, setResult] = useState<{ added: number; problems: string[] } | null>(null)

  function choose(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    e.target.value = '' // so the same file can be chosen again after fixing it
    if (!file) return
    setResult(null)
    save(async () => {
      const r = await api<{ added: number; problems: string[] }>('/members/import', { body: { csv: await file.text() } })
      setResult(r)
      if (r.added) onDone()
    })
  }

  return (
    <Dialog title="Import members from Excel" onClose={onClose}>
      {result?.added ? <p role="status">{result.added} members added. Add their fingerprints when they next visit.</p> : <>
        <p>In Excel, choose Save As and pick CSV. Use these headings in the first row: name, phone, plan, months, paid_until, branch.</p>
        <p className="quiet">Write dates like 2027-01-31. Leave paid_until empty for someone who has not paid. The plans must already exist here.</p>
        <div><button className="btn" onClick={() => download('members-example.csv', example)}><Download size={17} />Download an example</button></div>
        <Field label="CSV file"><input type="file" accept=".csv,text/csv" disabled={busy} onChange={choose} style={{ padding: '.5rem' }} /></Field>
        <ErrorText>{error}</ErrorText>
        {result && <div role="alert"><p className="error">Nobody was added. Fix these and choose the file again.</p><ul className="lines">{result.problems.map((p) => <li key={p}>{p}</li>)}</ul></div>}
      </>}
    </Dialog>
  )
}
