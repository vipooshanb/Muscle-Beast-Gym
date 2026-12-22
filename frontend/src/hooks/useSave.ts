import { useCallback, useState } from 'react'

/** Runs a save, and keeps track of "busy" and the error message. */
export function useSave() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const save = useCallback(async (work: () => Promise<void>) => {
    setBusy(true)
    setError('')
    try {
      await work()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }, [])
  return { busy, error, save, setError }
}
