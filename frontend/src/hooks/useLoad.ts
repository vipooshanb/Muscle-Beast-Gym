import { useCallback, useEffect, useState } from 'react'
import { api } from '@/lib/api'

/** Loads a path, and again whenever the path changes or reload() is called. With null, loads nothing. */
export function useLoad<T>(path: string | null, every = 0) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  const [n, setN] = useState(0)
  useEffect(() => {
    if (path === null) return
    let live = true
    const run = () => api<T>(path).then(
      (d) => { if (live) { setData(d); setError('') } },
      (e: Error) => { if (live) setError(e.message) },
    )
    run()
    const timer = every ? setInterval(run, every) : undefined
    return () => { live = false; clearInterval(timer) }
  }, [path, n, every])
  const reload = useCallback(() => setN((x) => x + 1), [])
  return { data, error, reload }
}
