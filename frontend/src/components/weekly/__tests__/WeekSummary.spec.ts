import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { weekName, type WeekReport } from '@/weekly'
import WeekSummary from '../WeekSummary.vue'

const REPORT: WeekReport = {
  first_day: '2026-12-20',
  last_day: '2026-12-26',
  trial: false,
  days: [3, 0, 5, 0, 0, 1, 0],
  tasks: 9,
  previous_tasks: 12,
  practised: [{ name: 'Logarytmy', tasks: 6, percent: 80 }],
  to_practise: [],
  sheets: [],
  homework: [
    {
      kind: 'temat',
      title: 'Ciągi',
      sheet: null,
      due_at: '2026-12-29',
      done: 2,
      total: 5,
      finished: false,
      result: null,
    },
  ],
  summary: 'Spokojny tydzień.',
  tip: 'Można zapytać o ciągi.',
}

describe('podsumowanie tygodnia', () => {
  it('pokazuje opis, dni nauki, zmianę i pracę domową', () => {
    const text = mount(WeekSummary, { props: { report: REPORT } }).text()

    expect(text).toContain('Spokojny tydzień.')
    expect(text).toContain('3 z 7')
    expect(text).toContain('o 3 mniej niż tydzień wcześniej')
    expect(text).toContain('Temat · wtorek, 29 grudnia')
    expect(text).toContain('2 z 5')
  })

  it('pomija części bez danych', () => {
    const text = mount(WeekSummary, { props: { report: REPORT } }).text()

    expect(text).not.toContain('Całe arkusze')
    expect(text).not.toContain('Warto do tego wrócić')
  })

  it('zaczyna dni od pierwszego dnia podsumowania', () => {
    const days = mount(WeekSummary, { props: { report: REPORT } }).findAll('ol li')

    expect(days[0]!.text()).toMatch(/^niedz/)
    expect(days[0]!.attributes('aria-label')).toContain('3 zadania')
  })

  it('nazywa tydzień na przełomie miesięcy', () => {
    expect(weekName(REPORT)).toBe('20–26 grudnia')
    expect(weekName({ first_day: '2026-12-28', last_day: '2027-01-03' })).toBe(
      '28 grudnia–3 stycznia',
    )
  })
})
