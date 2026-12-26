import { describe, it, expect } from 'vitest'

import { BASIC_MAP, E8_MAP, EXTENDED_MAP, TOPIC_MAPS } from '@/maps'
import { studyPlan } from '@/maps/studyPlan'
import type { MapProgress, TopicMap } from '@/maps/types'

// Sumy punktów zadań z bazy, w kolejności nauki.
const POINTS: Record<string, number[]> = {
  'matura-podstawowa': [
    7, 24, 15, 13, 49, 27, 3, 5, 34, 18, 40, 48, 5, 44, 55, 30, 79, 37, 17, 26, 29, 61,
  ],
  'matura-rozszerzona': [10, 36, 31, 103, 36, 53, 12, 36, 100, 85, 23, 59, 107, 36, 57, 74, 69],
  e8: [31, 10, 21, 40, 44, 20, 23, 81, 23, 20, 31, 41, 81, 10, 17, 12, 74, 9, 16, 11],
}
const EXAMS = [
  { map: BASIC_MAP as TopicMap, exam: '2027-05-05' },
  { map: EXTENDED_MAP as TopicMap, exam: '2027-05-11' },
  { map: E8_MAP as TopicMap, exam: '2027-05-11' },
]

const recent = { attempts: 0, correct: 0 }

function progressOf(map: TopicMap, points: number[], done: string[] = []): MapProgress<string> {
  return {
    topics: Object.fromEntries(
      map.graph.studyOrder.map((id, index) => [
        id,
        { total: 10, points: points[index]!, done: done.includes(id) ? 10 : 0, due: 0, recent },
      ]),
    ),
  }
}

function planFor(map: TopicMap, today: Date, exam: string, done: string[] = []) {
  const progress = progressOf(map, POINTS[map.examId]!, done)
  const plan = studyPlan(map, progress, today, exam)!
  const share = (stations: string[]) =>
    stations.reduce((sum, id) => sum + progress.topics[id]!.points!, 0) /
    POINTS[map.examId]!.reduce((a, b) => a + b)
  return { ...plan, shares: plan.months.map((month) => share(month.stations)) }
}

/** Dwadzieścia stacji po tyle samo punktów. */
const equal = (done: string[] = []) => progressOf(E8_MAP, Array(20).fill(10), done)
const sizes = (plan: ReturnType<typeof studyPlan>) => plan!.months.map((m) => m.stations.length)

describe('studyOrder', () => {
  it.each(TOPIC_MAPS)('has every station of $examId once', (map) => {
    expect([...map.graph.studyOrder].sort()).toEqual(Object.keys(map.graph.stations).sort())
  })
})

describe.each(EXAMS)('studyPlan for $map.examId', ({ map, exam }) => {
  it.each([
    ['December', new Date(2026, 11, 25)],
    ['January', new Date(2027, 0, 1)],
  ])('started in %s spreads the points evenly and leaves April and May', (_, today) => {
    const { months, hurry, shares } = planFor(map, today, exam)
    expect(hurry).toBe(false)
    expect(months.map((month) => month.key)).toEqual([
      '2027-01',
      '2027-02',
      '2027-03',
      '2027-04',
      '2027-05',
    ])
    expect(months.flatMap((month) => month.stations)).toEqual(map.graph.studyOrder)
    for (const share of shares.slice(0, 3)) {
      expect(share).toBeGreaterThan(0.25)
      expect(share).toBeLessThan(0.42)
    }
    expect(shares.slice(3)).toEqual([0, 0])
  })

  it('started in March begins with the topics worth the most points and uses April', () => {
    const { months, hurry, shares } = planFor(map, new Date(2027, 2, 1), exam)
    expect(hurry).toBe(true)
    expect(months.map((month) => month.key)).toEqual(['2027-03', '2027-04', '2027-05'])
    expect(shares[0]).toBeGreaterThan(0.4)
    expect(shares[0]).toBeLessThan(0.6)
    expect(months[2]!.stations).toEqual([])
    const points = months
      .flatMap((month) => month.stations)
      .map((id) => POINTS[map.examId]![map.graph.studyOrder.indexOf(id)]!)
    expect(points).toHaveLength(map.graph.studyOrder.length)
    expect(points).toEqual([...points].sort((a, b) => b - a))
  })

  it('started in April uses also the days left in May', () => {
    const { months, hurry, shares } = planFor(map, new Date(2027, 3, 1), exam)
    expect(hurry).toBe(true)
    expect(months.map((month) => month.key)).toEqual(['2027-04', '2027-05'])
    expect(shares[0]).toBeGreaterThan(0.6)
    expect(months[1]!.stations.length).toBeGreaterThan(0)
  })
})

describe('studyPlan', () => {
  it('gives equal stations equally to every month', () => {
    // Siedem miesięcy, z tego pięć na naukę.
    expect(sizes(studyPlan(E8_MAP, equal(), new Date(2026, 10, 1), '2027-05-11'))).toEqual([
      4, 4, 4, 4, 4, 0, 0,
    ])
  })

  it('splits also when the stations do not divide evenly', () => {
    const plan = sizes(studyPlan(E8_MAP, equal(), new Date(2027, 0, 1), '2027-05-11'))
    expect(plan.reduce((a, b) => a + b)).toBe(20)
    expect(plan.slice(0, 3).sort()).toEqual([6, 7, 7])
  })

  it('leaves out finished stations and spreads the rest again', () => {
    const done = E8_MAP.graph.studyOrder.slice(0, 5)
    const plan = studyPlan(E8_MAP, equal(done), new Date(2027, 0, 1), '2027-05-11')!
    expect(sizes(plan)).toEqual([5, 5, 5, 0, 0])
    expect(plan.months[0]!.stations[0]).toBe('proporcje')
  })

  it('gives a started month only as much as fits in the days left', () => {
    const plan = sizes(studyPlan(E8_MAP, equal(), new Date(2027, 0, 17), '2027-05-11'))
    expect(plan[0]).toBeLessThan(plan[1]!)
  })

  it('does not hurry a student who has little left in March', () => {
    const done = E8_MAP.graph.studyOrder.slice(0, 14)
    const plan = studyPlan(E8_MAP, equal(done), new Date(2027, 2, 1), '2027-05-11')!
    expect(plan.hurry).toBe(false)
    expect(sizes(plan)).toEqual([6, 0, 0])
  })

  it('finishes early when there is plenty of time', () => {
    const plan = sizes(studyPlan(E8_MAP, equal(), new Date(2026, 0, 1), '2027-05-11'))
    expect(plan).toHaveLength(17)
    expect(plan.filter(Boolean)).toHaveLength(8)
  })

  it('puts everything into the last month before the exam', () => {
    expect(sizes(studyPlan(E8_MAP, equal(), new Date(2027, 4, 2), '2027-05-11'))).toEqual([20])
  })

  it('has no plan from the exam day on, with everything done or without topics', () => {
    expect(studyPlan(E8_MAP, equal(), new Date(2027, 4, 11), '2027-05-11')).toBeUndefined()
    expect(studyPlan(E8_MAP, equal(), new Date(2027, 5, 1), '2027-05-11')).toBeUndefined()
    const all = equal([...E8_MAP.graph.studyOrder])
    expect(studyPlan(E8_MAP, all, new Date(2027, 0, 1), '2027-05-11')).toBeUndefined()
    expect(studyPlan(E8_MAP, { topics: {} }, new Date(2027, 0, 1), '2027-05-11')).toBeUndefined()
  })
})

describe('studyPlan with only the easiest stations', () => {
  const easyOrder = BASIC_MAP.graph.easyOrder!
  const today = new Date(2027, 0, 1)
  const planOf = (done: Record<string, number>, day = today, map: TopicMap = BASIC_MAP) => {
    const topics = Object.fromEntries(
      map.graph.studyOrder.map((id) => [
        id,
        { total: 40, points: 10, done: done[id] ?? 0, due: 0, recent },
      ]),
    )
    return studyPlan(map, { topics }, day, '2027-05-05', map.graph.easyOrder)!
  }
  const stations = (plan: ReturnType<typeof planOf>) => plan.months.flatMap((m) => m.stations)

  it('keeps their order, also when there is little time', () => {
    expect(planOf({}).easy).toBe(true)
    expect(stations(planOf({}))).toEqual(easyOrder)
    const april = planOf({}, new Date(2027, 3, 1))
    expect(stations(april)).toEqual(easyOrder)
    expect(april.hurry).toBe(false)
  })

  it('goes to the next station after 15 tasks', () => {
    expect(stations(planOf({ statystyka: 14 }))[0]).toBe('statystyka')
    expect(stations(planOf({ statystyka: 15 }))).toEqual(easyOrder.slice(1))
  })

  it('goes back to the whole plan when they are finished', () => {
    const plan = planOf(Object.fromEntries(easyOrder.map((id) => [id, 15])))
    expect(plan.easy).toBe(false)
    expect(stations(plan)).toEqual(BASIC_MAP.graph.studyOrder)
  })

  it('changes nothing on a map without such a list', () => {
    const plan = planOf({}, today, EXTENDED_MAP)
    expect(plan.easy).toBe(false)
    expect(stations(plan)).toEqual(EXTENDED_MAP.graph.studyOrder)
  })
})
