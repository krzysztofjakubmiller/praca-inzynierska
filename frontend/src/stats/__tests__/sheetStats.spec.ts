import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import SheetResults from '@/components/stats/SheetResults.vue'
import type { SolvedSheet } from '@/sheets'
import { changeSentence } from '@/stats/sheetStats'
import { sheetScores } from '@/stats/stats'

function solved(id: number, points: number, day: string, max_points = 50): SolvedSheet {
  return {
    id,
    source: 'Maj',
    year: 2026,
    month: 5,
    formula: 2023,
    points,
    max_points,
    finished_at: `${day}T12:00:00Z`,
    used_seconds: 6000,
  }
}

it('układa arkusze od najstarszego i liczy procent z punktów danego arkusza', () => {
  const scores = sheetScores([solved(2, 12, '2026-12-20', 20), solved(1, 20, '2026-12-01')])

  expect(scores.map(({ id, percent }) => [id, percent])).toEqual([
    [1, 40],
    [2, 60],
  ])
})

it.each([
  [[20], ''],
  [[20, 26], 'Od pierwszego arkusza: +12 punktów procentowych.'],
  [[20, 19], 'Od pierwszego arkusza: −2 punkty procentowe.'],
  [[20, 30, 20], 'Ostatni wynik jest taki sam jak w pierwszym arkuszu.'],
])('wyniki %j opisuje zdaniem „%s”', (points, sentence) => {
  const list = points.map((value, index) => solved(index, value, '2026-12-20')).reverse()

  expect(changeSentence(sheetScores(list))).toBe(sentence)
})

it('przy kilkunastu arkuszach rysuje każdą stację, a podpisuje część z ostatnią', () => {
  const sheets = sheetScores(
    Array.from({ length: 14 }, (_, index) => solved(index, 20 + index, '2026-12-20')).reverse(),
  )
  const chart = mount(SheetResults, { props: { sheets, target: null, width: 326 } })
  const values = chart.findAll('.chart__value').map((value) => value.text())

  expect(chart.findAll('.chart__station')).toHaveLength(14)
  expect(values.length).toBeLessThan(6)
  expect(values[values.length - 1]).toBe('66%')
})
