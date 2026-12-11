import { describe, expect, it } from 'vitest'
import { rankTopics, sheetsOf, type Analysis } from '@/analysis'

// Punkty z arkuszy maj 2023, maj 2024, maj 2025, marzec 2026 i godziny nauki z arkusza
// „Matura Tier Lista”, z którego pochodzi wzór.
const EXCEL: [string, number[], number][] = [
  ['potegi', [1, 1, 2, 3], 1],
  ['logarytmy', [1, 1, 1, 1], 1],
  ['procenty', [0, 0.5, 0, 0], 1],
  ['wartosc-bezwzgledna', [0, 0, 0, 0], 0.5],
  ['rownania-nierownosci', [1, 1, 4, 3], 1.5],
  ['funkcja-liniowa', [3, 3, 2, 2], 1.5],
  ['uklad-rownan', [2, 0.5, 2, 1], 1],
  ['funkcja-kwadratowa', [1, 4, 4, 3], 3],
  ['optymalizacja', [3, 4, 4, 2], 3],
  ['wielomiany', [1, 1, 2, 1], 1],
  ['wykresy', [3, 0, 4, 6], 2],
  ['ciagi', [4, 4, 6, 5], 1.5],
  ['trygonometria', [4, 3.5, 4.5, 3.5], 1],
  ['planimetria', [3.5, 2.5, 2.5, 6], 1.5],
  ['stereometria', [4.5, 3, 3, 3.5], 2.5],
  ['geometria-analityczna', [0, 2, 2, 4], 1],
  ['statystyka', [2, 2, 3, 2], 0.5],
  ['kombinatoryka', [1, 1, 1, 1], 1],
  ['rachunek-prawdopodobienstwa', [2, 2, 1, 1], 0.5],
  ['dowody-algebra', [2, 2, 2, 2], 1.5],
]
// W Excelu lata 2025 i 2026 miały wagę 2, a starsze 1. Ten sam stosunek daje waga 0,5 dla
// starszych przy pełnej wadze nowszych, więc wyniki powinny być takie same.
const OLDER_WEIGHT = 0.5
const SHEETS = [
  { kind: 'maj', year: 2023, month: 5 },
  { kind: 'maj', year: 2024, month: 5 },
  { kind: 'maj', year: 2025, month: 5 },
  { kind: 'probny', year: 2026, month: 3 },
]

function excelAnalysis(): Analysis {
  return {
    topics: EXCEL.map(([code], index) => ({ id: index + 1, code, name: code })),
    kinds: [],
    tasks: EXCEL.flatMap(([, points], index) =>
      SHEETS.map((sheet, column) => ({
        ...sheet,
        id: index * 10 + column,
        topic_id: index + 1,
        number: index + 1,
        subnumber: null,
        points: points[column]!,
        closed: true,
      })),
    ),
    params: {
      full_weight_from: 2025,
      older_weight: OLDER_WEIGHT,
      softening: 0.5,
      hours: Object.fromEntries(EXCEL.map(([code, , hours]) => [code, hours])),
    },
  }
}

describe('rankTopics', () => {
  it('daje te same wyniki co arkusz Excela', () => {
    const analysis = excelAnalysis()
    const ranked = rankTopics(analysis, analysis.tasks, OLDER_WEIGHT)
    const tier = (code: string) => ranked.find((topic) => topic.name === code)!.tier

    expect(ranked[0]!.name).toBe('ciagi')
    expect(tier('ciagi')).toBe(10)
    expect(tier('trygonometria')).toBeCloseTo(9.4825, 3)
    expect(tier('statystyka')).toBeCloseTo(7.1556, 3)
    expect(tier('wartosc-bezwzgledna')).toBe(0)
  })

  it('temat bez godzin nauki dostaje średnią', () => {
    const analysis = excelAnalysis()
    analysis.params.hours = { ciagi: 1, trygonometria: 3 }
    const ranked = rankTopics(analysis, analysis.tasks, OLDER_WEIGHT)

    // Logarytmy mają średnie 2 h, więc liczą się tylko punkty: (1 + 1) * 0,5 + 1 + 1.
    const logarytmy = ranked.find((topic) => topic.name === 'logarytmy')!
    const ciagi = ranked.find((topic) => topic.name === 'ciagi')!
    expect(logarytmy.tier / ciagi.tier).toBeCloseTo(3 / 2 / (15 / 1.5), 5)
  })

  it('przy zerowej wadze liczą się tylko nowsze arkusze', () => {
    const analysis = excelAnalysis()
    const ranked = rankTopics(analysis, analysis.tasks, 0)

    // Ciągi mają w 2025 i 2026 razem 11 punktów, wykresy 10, ale przy 1,5 h zamiast 2 h.
    const tier = (code: string) => ranked.find((topic) => topic.name === code)!.tier
    expect(tier('ciagi')).toBe(10)
    expect(tier('wykresy') / tier('ciagi')).toBeCloseTo(10 / 1.6875 / (11 / 1.4375), 5)
  })

  it('bez punktów wszystkie tematy mają zero', () => {
    const analysis = excelAnalysis()
    expect(rankTopics(analysis, [], OLDER_WEIGHT).every((topic) => topic.tier === 0)).toBe(true)
  })
})

describe('sheetsOf', () => {
  it('układa arkusze od najstarszego', () => {
    const analysis = excelAnalysis()
    expect(sheetsOf(analysis.tasks).map((sheet) => sheet.key)).toEqual([
      'maj-2023-5',
      'maj-2024-5',
      'maj-2025-5',
      'probny-2026-3',
    ])
  })
})
