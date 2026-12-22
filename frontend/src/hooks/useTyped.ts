import { useEffect, useState } from 'react'

/** The text, once the person stops typing for a moment. */
export function useTyped(text: string, wait = 250) {
  const [value, setValue] = useState(text)
  useEffect(() => {
    const timer = setTimeout(() => setValue(text), wait)
    return () => clearTimeout(timer)
  }, [text, wait])
  return value
}
