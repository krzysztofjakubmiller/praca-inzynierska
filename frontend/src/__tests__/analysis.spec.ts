import { describe, expect, it } from 'vitest'
import { rankTopics, sheetsOf, type Analysis } from '@/analysis'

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
        topic_id: index + 1,
        points: points[column]!,
      })),
    ),
    params: {
      full_points: 50,
      full_weight_from: 2025,
      older_weight: 0.5,
    },
  }
}

describe('rankTopics', () => {
  it('liczy punkty ze starszych lat z mniejszą wagą', () => {
    const analysis = sampleAnalysis()
    const ranked = rankTopics(analysis, analysis.tasks)
    const points = (code: string) => ranked.find((topic) => topic.code === code)!.points

    // Ciągi: (4 + 4) * 0,5 + 6 + 5 = 15, trygonometria: (4 + 3,5) * 0,5 + 4,5 + 3,5 = 11,75.
    expect(ranked[0]!.code).toBe('ciagi')
    expect(points('trygonometria') / points('ciagi')).toBeCloseTo(11.75 / 15, 5)
  })

  it('przelicza punkty na cały arkusz, więc razem dają jego maksimum', () => {
    const analysis = sampleAnalysis()
    const total = rankTopics(analysis, analysis.tasks).reduce((sum, topic) => sum + topic.points, 0)
    expect(total).toBeCloseTo(50, 5)
  })

  it('podaje, w ilu arkuszach był temat, a tematy bez punktów pomija', () => {
    const analysis = sampleAnalysis()
    const tasks = analysis.tasks.filter((task) => task.points > 0)
    const ranked = rankTopics(analysis, tasks)

    expect(ranked.find((topic) => topic.code === 'wykresy')!.sheets).toBe(3)
    expect(ranked.some((topic) => topic.code === 'wartosc-bezwzgledna')).toBe(false)
    expect(rankTopics(analysis, [])).toEqual([])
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
