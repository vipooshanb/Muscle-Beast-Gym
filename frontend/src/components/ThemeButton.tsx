import { useState } from 'react'
import { Moon, Sun } from 'lucide-react'
import { saveTheme, savedTheme } from '@/lib/theme'

export default function ThemeButton() {
  const [theme, setTheme] = useState(savedTheme)
  const next = theme === 'dark' ? 'light' : 'dark'
  return (
    <button className="icon-btn" aria-label={`Change to ${next} theme`} title={`Change to ${next} theme`} onClick={() => { saveTheme(next); setTheme(next) }}>
      {theme === 'dark' ? <Sun size={19} /> : <Moon size={19} />}
    </button>
  )
}
