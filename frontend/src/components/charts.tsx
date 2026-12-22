import { useEffect, useId, useRef, useState, type ReactNode } from 'react'

const SERIES = ['var(--s1)', 'var(--s2)', 'var(--s3)', 'var(--s4)']
const H = 230, TOP = 14, BOTTOM = 28, LEFT = 44
const short = (n: number) => (n >= 1_000_000 ? `${+(n / 1e6).toFixed(1)}M` : n >= 1000 ? `${+(n / 1000).toFixed(1)}k` : String(n))

function useWidth() {
  const ref = useRef<HTMLDivElement>(null)
  const [w, setW] = useState(600)
  useEffect(() => {
    const el = ref.current!
    const o = new ResizeObserver(() => setW(el.clientWidth - 48))
    o.observe(el)
    return () => o.disconnect()
  }, [])
  return [ref, w] as const
}

function niceMax(max: number) {
  const step = 10 ** Math.floor(Math.log10(Math.max(max, 4) / 4))
  const tick = [1, 2, 2.5, 5, 10].map((m) => m * step).find((t) => t * 4 >= max && Number.isInteger(t))!
  return tick * 4
}

function Axis({ max, w }: { max: number; w: number }) {
  return <>{[0, 1, 2, 3, 4].map((i) => {
    const y = TOP + (H - TOP - BOTTOM) * (1 - i / 4)
    return <g key={i}><line className="gridline" x1={LEFT} x2={w} y1={y} y2={y} /><text x={LEFT - 10} y={y + 4} textAnchor="end">{short((max * i) / 4)}</text></g>
  })}</>
}

function DataTable({ heads, rows }: { heads: string[]; rows: (string | number)[][] }) {
  return <div className="sr"><table><thead><tr>{heads.map((h) => <th key={h}>{h}</th>)}</tr></thead><tbody>{rows.map((r) => <tr key={r[0]}>{r.map((c, i) => <td key={i}>{c}</td>)}</tr>)}</tbody></table></div>
}

/** A smooth line through every point that never goes above or below them. */
function curve(p: [number, number][]) {
  const slope = p.slice(1).map(([x, y], i) => (y - p[i][1]) / (x - p[i][0]))
  const at = p.map((_, i) => (i === 0 || i === p.length - 1 || slope[i - 1] * slope[i] <= 0 ? 0 : (2 * slope[i - 1] * slope[i]) / (slope[i - 1] + slope[i])))
  return p.reduce((d, [x, y], i) => {
    if (!i) return `M${x} ${y}`
    const third = (x - p[i - 1][0]) / 3
    return `${d}C${x - 2 * third} ${p[i - 1][1] + at[i - 1] * third} ${x - third} ${y - at[i] * third} ${x} ${y}`
  }, '')
}

export interface Point { label: string; full: string; value: number }

export function LineChart({ points, show }: { points: Point[]; show: (n: number) => string }) {
  const [ref, w] = useWidth()
  const [on, setOn] = useState<number | null>(null)
  const max = niceMax(Math.max(...points.map((p) => p.value)))
  const x = (i: number) => LEFT + 14 + (i * (w - LEFT - 40)) / Math.max(points.length - 1, 1)
  const y = (v: number) => TOP + (H - TOP - BOTTOM) * (1 - v / max)
  const line = curve(points.map((p, i) => [x(i), y(p.value)]))
  const fade = useId()
  const last = points.length - 1
  const every = Math.ceil(points.length / Math.max(Math.floor((w - LEFT) / 64), 1)) // as many labels as fit
  const dots = points.length <= 14
  return (
    <div className="chart" ref={ref}>
      <svg height={H} aria-hidden="true" onPointerLeave={() => setOn(null)}
        onPointerMove={(e) => {
          const at = e.clientX - e.currentTarget.getBoundingClientRect().left
          setOn(points.reduce((best, _, i) => (Math.abs(x(i) - at) < Math.abs(x(best) - at) ? i : best), 0))
        }}>
        <rect width={w} height={H} fill="transparent" />
        <defs><linearGradient id={fade} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="var(--s1)" stopOpacity=".34" /><stop offset="1" stopColor="var(--s1)" stopOpacity="0" /></linearGradient></defs>
        <Axis max={max} w={w} />
        <path d={`${line}L${x(last)} ${y(0)}L${x(0)} ${y(0)}Z`} fill={`url(#${fade})`} />
        {on !== null && <line x1={x(on)} x2={x(on)} y1={TOP} y2={H - BOTTOM} stroke="var(--edge-hover)" />}
        <path d={line} fill="none" stroke="var(--s1)" strokeWidth="2" strokeLinejoin="round" />
        {points.map((p, i) => (
          <g key={p.full}>
            {(dots || on === i) && <circle cx={x(i)} cy={y(p.value)} r={on === i ? 6 : 4.5} fill="var(--s1)" stroke="var(--card)" strokeWidth="2" />}
            {(last - i) % every === 0 && <text x={x(i)} y={H - 6} textAnchor="middle">{p.label}</text>}
          </g>
        ))}
      </svg>
      {on !== null && <div className="tip" style={{ left: 24 + x(on), top: y(points[on].value) - 12 }}><b>{show(points[on].value)}</b>{points[on].full}</div>}
      <DataTable heads={['Period', 'Value']} rows={points.map((p) => [p.full, show(p.value)])} />
    </div>
  )
}

export interface Group { label: string; full: string; values: number[] }

export function BarChart({ groups, names, show }: { groups: Group[]; names: string[]; show: (n: number) => string }) {
  const [ref, w] = useWidth()
  const [on, setOn] = useState<number | null>(null)
  const max = niceMax(Math.max(...groups.flatMap((g) => g.values)))
  const slot = (w - LEFT) / groups.length
  const n = names.length
  const bar = Math.min(n > 1 ? 24 : 36, (slot * 0.7) / n)
  const y = (v: number) => TOP + (H - TOP - BOTTOM) * (1 - v / max)
  const centre = (i: number) => LEFT + slot * (i + 0.5)
  return (
    <>
      {n > 1 && <div className="legend">{names.map((s, i) => <span key={s}><i className="key" style={{ background: SERIES[i] }} />{s}</span>)}</div>}
      <div className="chart" ref={ref}>
        <svg height={H} aria-hidden="true" onPointerLeave={() => setOn(null)}>
          <Axis max={max} w={w} />
          {groups.map((g, i) => (
            <g key={g.full} onPointerEnter={() => setOn(i)}>
              <rect x={centre(i) - slot / 2} y={0} width={slot} height={H} fill="transparent" />
              {g.values.map((v, s) => {
                const left = centre(i) - (bar * n + 2 * (n - 1)) / 2 + s * (bar + 2), top = y(v), r = Math.min(4, y(0) - top)
                // With one series, the newest day stands out.
                return <path key={s} fill={n > 1 || i === groups.length - 1 || on === i ? SERIES[s] : 'var(--bar)'}
                  d={`M${left} ${y(0)}V${top + r}q0 ${-r} ${r} ${-r}h${bar - 2 * r}q${r} 0 ${r} ${r}V${y(0)}Z`} />
              })}
              <text x={centre(i)} y={H - 6} textAnchor="middle">{g.label}</text>
            </g>
          ))}
        </svg>
        {on !== null && (
          <div className="tip" style={{ left: 24 + centre(on), top: y(Math.max(...groups[on].values)) - 8 }}>
            {groups[on].values.map((v, s) => <b key={s}>{n > 1 && `${names[s]} `}{show(v)}</b>)}{groups[on].full}
          </div>
        )}
        <DataTable heads={['Period', ...names]} rows={groups.map((g) => [g.full, ...g.values.map(show)])} />
      </div>
    </>
  )
}

export function Donut({ parts, centre }: { parts: { name: string; value: number }[]; centre: ReactNode }) {
  // Gold is gold and silver is silver; other plans take the colours that are left, by name.
  const shown = parts.length > 4 ? [...parts.slice(0, 3), { name: 'Other', value: parts.slice(3).reduce((a, p) => a + p.value, 0) }] : parts
  const metals: Record<string, string> = { Gold: SERIES[0], Platinum: SERIES[1], Silver: SERIES[3] }
  const free = SERIES.filter((c) => !shown.some((p) => metals[p.name] === c))
  const others = shown.map((p) => p.name).filter((n) => !metals[n]).sort()
  const colour = (name: string) => metals[name] ?? free[others.indexOf(name)]
  const total = shown.reduce((a, p) => a + p.value, 0)
  const R = 62, C = 2 * Math.PI * R
  let from = 0
  return (
    <div className="donut">
      <figure>
        <svg viewBox="0 0 160 160" aria-hidden="true">
          <g transform="rotate(-90 80 80)" fill="none" strokeWidth="18">
            {shown.map((p) => {
              const size = (p.value / total) * C, start = from
              from += size
              return <circle key={p.name} cx="80" cy="80" r={R} stroke={colour(p.name)} strokeDasharray={`${Math.max(size - (shown.length > 1 ? 2 : 0), 0)} ${C}`} strokeDashoffset={-start} />
            })}
          </g>
        </svg>
        <figcaption>{centre}</figcaption>
      </figure>
      <ul className="lines">
        {shown.map((p) => (
          <li key={p.name}><span><i className="key" style={{ background: colour(p.name) }} />{p.name}</span><span className="num">{p.value} <span className="quiet">({Math.round((p.value / total) * 100)}%)</span></span></li>
        ))}
      </ul>
    </div>
  )
}
