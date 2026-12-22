import type { Item, ProgramDay, ReadyProgram } from '@/types/api'
import { plural } from './format'

const energy = (days: ProgramDay[]) => Math.round(days.flatMap((d) => d.items).reduce((a, i) => a + (i.kcal ?? 0), 0) / days.length / 10) * 10
export function summary(p: ReadyProgram) {
  const items = p.days.reduce((a, d) => a + d.items.length, 0)
  const kcal = p.kind === 'meal' ? energy(p.days) : 0
  return `${plural(p.days.length, 'day')}, ${p.kind === 'workout' ? plural(items, 'exercise') : kcal ? `about ${kcal.toLocaleString('en-US')} kcal a day` : plural(items, 'food')}`
}
export const itemText = (i: Item) => (i.meal
  ? [i.meal, i.kcal && `about ${i.kcal} kcal`]
  : [`${plural(i.sets ?? 1, 'set')} of ${i.reps}`, i.rest && `rest ${i.rest} seconds`]).filter(Boolean).join(', ')
