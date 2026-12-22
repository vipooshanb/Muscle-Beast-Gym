export type Theme = 'light' | 'dark'
const KEY = 'mb.theme'

/** Light, unless this person chose dark on this device. */
export const savedTheme = (): Theme => {
  try { return localStorage.getItem(KEY) === 'dark' ? 'dark' : 'light' } catch { return 'light' }
}
export function applyTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme
}
export function saveTheme(theme: Theme) {
  applyTheme(theme)
  try { localStorage.setItem(KEY, theme) } catch { /* private window: keeps until the page is closed */ }
}
