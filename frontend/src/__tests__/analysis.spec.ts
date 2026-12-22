import { describe, expect, it } from 'vitest'
import { pointsPerSheet, rankTopics, sheetsOf, type Analysis } from '@/analysis'

// Punkty z arkuszy maj 2023, maj 2024, maj 2025 i marzec 2026.
const POINTS: [string, number[]][] = [
  ['potegi', [1, 1, 2, 3]],
  ['logarytmy', [1, 1, 1, 1]],
  ['procenty', [0, 0.5, 0, 0]],
  ['wartosc-bezwzgledna', [0, 0, 0, 0]],
  ['rownania-nierownosci', [1, 1, 4, 3]],
  ['funkcja-liniowa', [3, 3, 2, 2]],
  ['uklad-rownan', [2, 0.5, 2, 1]],
  ['funkcja-kwadratowa', [1, 4, 4, 3]],
  ['optymalizacja', [3, 4, 4, 2]],
  ['wielomiany', [1, 1, 2, 1]],
  ['wykresy', [3, 0, 4, 6]],
  ['ciagi', [4, 4, 6, 5]],
  ['trygonometria', [4, 3.5, 4.5, 3.5]],
  ['planimetria', [3.5, 2.5, 2.5, 6]],
  ['stereometria', [4.5, 3, 3, 3.5]],
  ['geometria-analityczna', [0, 2, 2, 4]],
  ['statystyka', [2, 2, 3, 2]],
  ['kombinatoryka', [1, 1, 1, 1]],
  ['rachunek-prawdopodobienstwa', [2, 2, 1, 1]],
  ['dowody-algebra', [2, 2, 2, 2]],
]
const OLDER_WEIGHT = 0.5
const SHEETS = [
  { kind: 'maj', year: 2023, month: 5 },
  { kind: 'maj', year: 2024, month: 5 },
  { kind: 'maj', year: 2025, month: 5 },
  { kind: 'probny', year: 2026, month: 3 },
]

function sampleAnalysis(): Analysis {
  return {
    topics: POINTS.map(([code], index) => ({ id: index + 1, code, name: code })),
    kinds: [],
    tasks: POINTS.flatMap(([, points], index) =>
      SHEETS.map((sheet, column) => ({
        ...sheet,
        id: index * 10 + column,
        topic_id: index + 1,
        number: index + 1,
        subnumber: null,
        points: points[column]!,
        closed: true,
        checked: true,
      })),
    ),
    params: {
      full_points: 50,
      full_weight_from: 2025,
      older_weight: OLDER_WEIGHT,
    },
  }
}

describe('rankTopics', () => {
  it('liczy punkty ze starszych lat z mniejszą wagą', () => {
    const analysis = sampleAnalysis()
    const ranked = rankTopics(analysis, analysis.tasks, OLDER_WEIGHT)
    const tier = (code: string) => ranked.find((topic) => topic.name === code)!.tier

    // Ciągi: (4 + 4) * 0,5 + 6 + 5 = 15, trygonometria: (4 + 3,5) * 0,5 + 4,5 + 3,5 = 11,75.
    expect(ranked[0]!.name).toBe('ciagi')
    expect(tier('ciagi')).toBe(10)
    expect(tier('trygonometria')).toBeCloseTo((11.75 / 15) * 10, 5)
    expect(tier('wartosc-bezwzgledna')).toBe(0)
  })

  it('przy zerowej wadze liczą się tylko nowsze arkusze', () => {
    const analysis = sampleAnalysis()
    const ranked = rankTopics(analysis, analysis.tasks, 0)

    // Ciągi mają w 2025 i 2026 razem 11 punktów, wykresy 10.
    const tier = (code: string) => ranked.find((topic) => topic.name === code)!.tier
    expect(tier('ciagi')).toBe(10)
    expect(tier('wykresy')).toBeCloseTo((10 / 11) * 10, 5)
  })

  it('bez punktów wszystkie tematy mają zero', () => {
    const analysis = sampleAnalysis()
    expect(rankTopics(analysis, [], OLDER_WEIGHT).every((topic) => topic.tier === 0)).toBe(true)
  })
})

describe('pointsPerSheet', () => {
  it('przelicza niepełny arkusz na cały', () => {
    const { tasks } = sampleAnalysis()
    const task = (topic_id: number, points: number) => ({ ...tasks[0]!, topic_id, points })

    // Temat ma 6 z 24 punktów, czyli ćwierć arkusza.
    expect(pointsPerSheet([task(1, 6), task(2, 18)], 1, 50)).toBe(12.5)
    expect(pointsPerSheet([task(1, 6), task(2, 18)], 3, 50)).toBe(0)
    expect(pointsPerSheet([], 1, 50)).toBe(0)
  })
})

describe('sheetsOf', () => {
  it('układa arkusze od najstarszego', () => {
    const analysis = sampleAnalysis()
    expect(sheetsOf(analysis.tasks).map((sheet) => sheet.key)).toEqual([
      'maj-2023-5',
      'maj-2024-5',
      'maj-2025-5',
      'probny-2026-3',
    ])
  })
})
