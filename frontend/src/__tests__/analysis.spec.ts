import { describe, expect, it } from 'vitest'
import {
  compareLatest,
  pointsPerSheet,
  rankTopics,
  sheetsOf,
  taskColor,
  tenTasks,
  type Analysis,
} from '@/analysis'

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
    const share = (code: string) => ranked.find((topic) => topic.name === code)!.share

    // Ciągi: (4 + 4) * 0,5 + 6 + 5 = 15, trygonometria: (4 + 3,5) * 0,5 + 4,5 + 3,5 = 11,75.
    // Wszystkie tematy: (39 + 38) * 0,5 + 50 + 50 = 138,5.
    expect(ranked[0]!.name).toBe('ciagi')
    expect(share('ciagi')).toBeCloseTo(15 / 138.5, 5)
    expect(share('trygonometria')).toBeCloseTo(11.75 / 138.5, 5)
    expect(share('wartosc-bezwzgledna')).toBe(0)
    expect(ranked.reduce((sum, topic) => sum + topic.share, 0)).toBeCloseTo(1, 5)
  })

  it('przy zerowej wadze liczą się tylko nowsze arkusze', () => {
    const analysis = sampleAnalysis()
    const ranked = rankTopics(analysis, analysis.tasks, 0)

    // Ciągi mają w 2025 i 2026 razem 11 punktów ze 100, wykresy 10.
    const share = (code: string) => ranked.find((topic) => topic.name === code)!.share
    expect(share('ciagi')).toBeCloseTo(0.11, 5)
    expect(share('wykresy')).toBeCloseTo(0.1, 5)
  })

  it('bez punktów wszystkie tematy mają zero', () => {
    const analysis = sampleAnalysis()
    expect(rankTopics(analysis, [], OLDER_WEIGHT).every((topic) => topic.share === 0)).toBe(true)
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

describe('compareLatest', () => {
  const { tasks, ...rest } = sampleAnalysis()
  const task = (topic_id: number, year: number, points: number, kind = 'maj') => ({
    ...tasks[0]!,
    topic_id,
    year,
    points,
    kind,
  })
  const analysis: Analysis = {
    ...rest,
    tasks: [
      task(1, 2024, 30),
      task(2, 2024, 20),
      task(1, 2025, 20),
      task(2, 2025, 30),
      task(1, 2026, 10),
      task(2, 2026, 30),
      task(3, 2026, 10),
      task(1, 2027, 50, 'probny'),
    ],
  }

  it('porównuje najnowszy arkusz rodzaju z wcześniejszymi tego samego rodzaju', () => {
    const { latest, past, topics } = compareLatest(analysis, 'maj')

    expect(latest.year).toBe(2026)
    expect(past.map((sheet) => sheet.year)).toEqual([2024, 2025])
    // Tematy 1 i 3 mają teraz po 10 punktów, wyżej jest ten, który wcześniej dawał więcej.
    expect(topics.map(({ id, now, before, moved }) => [id, now, before, moved])).toEqual([
      [2, 30, 25, 1],
      [1, 10, 25, -1],
      [3, 10, 0, 0],
    ])
  })

  it('jedyny arkusz rodzaju nie ma z czym się porównać', () => {
    const { latest, past, topics } = compareLatest(analysis, 'probny')

    expect(latest.year).toBe(2027)
    expect(past).toEqual([])
    expect(topics.map((topic) => topic.id)).toEqual([1])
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

describe('tenTasks', () => {
  const withPoints = (points: number[]) =>
    points.map((value) => ({ ...sampleAnalysis().tasks[0]!, points: value }))
  const repeat = (count: number, points: number) => Array<number>(count).fill(points)

  it('zachowuje proporcje przy większej liczbie zadań', () => {
    const tasks = withPoints([...repeat(17, 1), ...repeat(3, 2), ...repeat(11, 3)])
    expect(tenTasks(tasks)).toEqual([3, 3, 3, 3, 2, 1, 1, 1, 1, 1])
  })

  it('powtarza zadania, gdy jest ich mniej niż dziesięć', () => {
    expect(tenTasks(withPoints([1, 2]))).toEqual([2, 2, 2, 2, 2, 1, 1, 1, 1, 1])
    expect(tenTasks(withPoints([4]))).toEqual(repeat(10, 4))
  })
})

describe('taskColor', () => {
  it('biały tekst mają tylko zadania z górnej połowy skali', () => {
    const colors = [1, 2, 3, 4, 5].map((points) => taskColor(points, 5).color)
    expect(colors).toEqual(['var(--ink)', 'var(--ink)', 'var(--ink)', 'white', 'white'])
  })

  it('gdy wszystkie zadania są za punkt, kolor jest jasny', () => {
    expect(taskColor(1, 1).color).toBe('var(--ink)')
  })
})
