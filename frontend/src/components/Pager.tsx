import { ChevronLeft, ChevronRight } from 'lucide-react'

export default function Pager({ page, size, total, go }: { page: number; size: number; total: number; go: (page: number) => void }) {
  if (total <= size) return null
  const last = Math.ceil(total / size)
  return (
    <nav className="pager" aria-label="Pages">
      <span className="quiet">{(page - 1) * size + 1} to {Math.min(page * size, total)} of {total}</span>
      <button className="btn small" disabled={page <= 1} onClick={() => go(page - 1)}><ChevronLeft size={16} />Back</button>
      <button className="btn small" disabled={page >= last} onClick={() => go(page + 1)}>Next<ChevronRight size={16} /></button>
    </nav>
  )
}
