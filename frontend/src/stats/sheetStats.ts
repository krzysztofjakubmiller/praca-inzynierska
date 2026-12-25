import type { SheetScore } from '@/stats/stats'
import { plural } from '@/utils/plural'

export function average(values: readonly number[]): number {
  return Math.round(values.reduce((sum, value) => sum + value, 0) / values.length)
}

/** „+12”, „−3” albo „0”. */
export function signed(change: number): string {
  if (change === 0) return '0'
  return change > 0 ? `+${change}` : `−${-change}`
}

/** Zdanie o zmianie wyniku; przy jednym arkuszu nie ma czego porównać. */
export function changeSentence(scores: readonly SheetScore[]): string {
  if (scores.length < 2) return ''
  const change = scores[scores.length - 1]!.percent - scores[0]!.percent
  if (change === 0) return 'Ostatni wynik jest taki sam jak w pierwszym arkuszu.'
  const unit = plural(Math.abs(change), [
    'punkt procentowy',
    'punkty procentowe',
    'punktów procentowych',
  ])
  return `Od pierwszego arkusza: ${signed(change)} ${unit}.`
}
