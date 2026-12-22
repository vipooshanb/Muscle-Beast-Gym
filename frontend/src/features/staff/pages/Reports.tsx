import { useState } from 'react'
import { Download, TrendingDown, TrendingUp, Wallet } from 'lucide-react'
import { format, rupees } from '@/lib/format'
import { download } from '@/lib/download'
import { useLoad } from '@/hooks/useLoad'
import { BarChart } from '@/components/charts'
import { Head, Loading, Stats } from '@/components/ui'

interface Data { months: { month: string; income: number; expenses: number }[]; methods: [string, number][]; plans: [string, number][] }
const how: Record<string, string> = { cash: 'Cash', card: 'Card', bank: 'Bank transfer' }

const money = (n: number) => (n < 0 ? `−${rupees(-n)}` : rupees(n))

function Split({ title, rows }: { title: string; rows: [string, number][] }) {
  const max = Math.max(...rows.map((r) => r[1]), 1)
  return (
    <section className="card pad">
      <h2>{title}</h2>
      <ul className="split">{rows.map(([name, n]) => <li key={name}><span>{name}</span><b className="num">{rupees(n)}</b><i style={{ width: `${(n / max) * 100}%` }} /></li>)}</ul>
      {!rows.length && <p className="quiet">No payments in this period.</p>}
    </section>
  )
}

export default function Reports() {
  const [months, setMonths] = useState('6')
  const { data, error } = useLoad<Data>(`/reports?months=${months}`)
  if (!data) return <Loading error={error} />
  const name = (m: string) => format(m, { month: 'long', year: 'numeric' })
  const sum = (k: 'income' | 'expenses') => data.months.reduce((a, m) => a + m[k], 0)
  const rows = [['Month', 'Income', 'Expenses', 'Profit'], ...data.months.map((m) => [name(m.month), m.income, m.expenses, m.income - m.expenses])]
  return (
    <>
      <Head title="Reports & Analytics" text="Income is the payments received. Profit is income minus the expenses you entered.">
        <select className="pick" aria-label="Period" value={months} onChange={(e) => setMonths(e.target.value)}>
          {[3, 6, 12].map((n) => <option key={n} value={n}>Last {n} months</option>)}
        </select>
        <button className="btn" onClick={() => download('gym-report.csv', rows.map((r) => r.join(',')).join('\n'))}><Download size={17} />Download for Excel</button>
      </Head>
      <Stats items={[
        { label: 'Income', value: money(sum('income')), note: `Last ${months} months`, icon: TrendingUp, tone: 'green' },
        { label: 'Expenses', value: money(sum('expenses')), note: `Last ${months} months`, icon: TrendingDown, tone: 'red' },
        { label: 'Profit', value: money(sum('income') - sum('expenses')), note: `Last ${months} months`, icon: Wallet },
      ]} />
      <section className="card">
        <div className="card-head"><div><h2>Income and expenses</h2></div></div>
        <BarChart names={['Income', 'Expenses']} show={rupees} groups={data.months.map((m) => ({ label: format(m.month, { month: 'short' }), full: name(m.month), values: [m.income, m.expenses] }))} />
        <div className="scroll">
          <table>
            <thead><tr><th>Month</th><th className="right">Income</th><th className="right">Expenses</th><th className="right">Profit</th></tr></thead>
            <tbody>{[...data.months].reverse().map((m) => <tr key={m.month}><td>{name(m.month)}</td><td className="right">{rupees(m.income)}</td><td className="right">{rupees(m.expenses)}</td><td className="right"><b>{money(m.income - m.expenses)}</b></td></tr>)}</tbody>
          </table>
        </div>
      </section>
      <div className="grid-2">
        <Split title="Income by plan" rows={data.plans} />
        <Split title="How people pay" rows={data.methods.map(([k, n]) => [how[k], n])} />
      </div>
    </>
  )
}
