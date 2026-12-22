import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import { applyTheme, savedTheme } from './lib/theme'

applyTheme(savedTheme()) // before the first paint, so dark does not flash white

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
