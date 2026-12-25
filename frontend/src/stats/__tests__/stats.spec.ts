import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises } from '@vue/test-utils'
import { BASIC_MAP, EXTENDED_MAP } from '@/maps'
import { BASIC_DEMO_PROGRESS } from '@/maps/basic/demoProgress'
import { dueTotal } from '@/maps/nextStep'
import type { TopicMap } from '@/maps/types'
import { profile, type Profile } from '@/profile'
import { demoProgressStats } from '@/stats/demoStats'
import {
  currentStreak,
  daysBetween,
  examForecast,
  lineStats,
  longestStreak,
  shiftDay,
  topicStates,
  useStudentStats,
  weakestTopics,
} from '@/stats/stats'

// Dwie linie z przesiadką „b”: jej zadania liczą się tylko na pierwszej linii.
const SMALL_MAP: TopicMap = {
  examId: 'matura-podstawowa',
  graph: {
    stations: {
      a: { name: 'A', difficulty: 0, description: '' },
      b: { name: 'B', difficulty: 1, description: '' },
      c: { name: 'C', difficulty: 2, description: '' },
    },
    lines: [
      { id: 'pierwsza', name: 'Pierwsza', color: 1, stations: ['a', 'b'] },
      { id: 'druga', name: 'Druga', color: 2, stations: ['b', 'c'] },
    ],
    start: 'a',
    studyOrder: ['a', 'b', 'c'],
  },
  layout: { points: { a: { x: 0, y: 0 }, b: { x: 1, y: 0 }, c: { x: 2, y: 0 } } },
}

const SMALL_PROGRESS = {
  topics: {
    a: { total: 10, done: 10, due: 0, recent: { attempts: 10, correct: 9 } },
    b: { total: 20, done: 5, due: 2, recent: { attempts: 6, correct: 2 } },
  },
}

describe('lineStats', () => {
  it('counts a transfer station only on its first line', () => {
    expect(lineStats(SMALL_MAP, SMALL_PROGRESS, { a: 10, b: 20, c: 30 })).toEqual([
      { name: 'Pierwsza', color: 1, total: 30, done: 15 },
      { name: 'Druga', color: 2, total: 30, done: 0 },
    ])
  })
})

describe('topicStates', () => {
  it('counts every topic once', () => {
    expect(topicStates(SMALL_MAP, SMALL_PROGRESS)).toEqual({
      mastered: 1,
      learning: 0,
      weak: 1,
      untouched: 1,
    })
  })
})

describe('weakestTopics', () => {
  it('starts with the lowest score and skips topics without one', () => {
    expect(weakestTopics(SMALL_MAP, SMALL_PROGRESS).map((topic) => topic.name)).toEqual(['B', 'A'])
  })
})

describe('streaks', () => {
  it('counts the current streak even before learning today', () => {
    expect(currentStreak([3, 0, 2, 4, 0])).toBe(2)
    expect(currentStreak([3, 0, 2, 4, 1])).toBe(3)
    expect(currentStreak([3, 0, 0])).toBe(0)
  })

  it('finds the longest streak', () => {
    expect(longestStreak([1, 1, 0, 1, 1, 1, 0])).toBe(3)
  })
})

describe('dates', () => {
  it('counts whole days between two dates', () => {
    expect(daysBetween('2026-10-16', '2027-05-05')).toBe(201)
  })

  it('moves a date by days', () => {
    expect(shiftDay('2026-12-30', 3)).toBe('2027-01-02')
  })
})

describe('demo statistics', () => {
  it('agree with the demo map', () => {
    const stats = demoProgressStats('matura-podstawowa')

    expect(stats.reviewsAhead[0]).toBe(dueTotal(BASIC_DEMO_PROGRESS))
    expect(stats.lines.map((line) => line.name)).toEqual(
      BASIC_MAP.graph.lines.map((line) => line.name),
    )
    const topics = Object.values(stats.states).reduce((sum, count) => sum + count, 0)
    expect(topics).toBe(Object.keys(BASIC_MAP.graph.stations).length)
  })

  it('cover 20 weeks and the next two weeks of reviews', () => {
    const stats = demoProgressStats('matura-rozszerzona')

    expect(stats.days).toHaveLength(140)
    expect(stats.reviewsAhead).toHaveLength(14)
    expect(stats.lines).toHaveLength(EXTENDED_MAP.graph.lines.length)
  })
})

describe('prognoza wyniku', () => {
  const topic = (points: number, attempts: number, correct: number) => ({
    total: 10,
    points,
    done: attempts,
    due: 0,
    recent: { attempts, correct },
  })

  it('liczy przedział z wag, skuteczności i marginesu', () => {
    // 30·0,8 + 20·0,5 + 10·0,9 + 20·0,6 = 55 punktów; ruszone tematy ważą 80; margines 50/√36.
    const topics = {
      funkcje: topic(30, 10, 8),
      planimetria: topic(20, 6, 3),
      ciągi: topic(10, 10, 9),
      równania: topic(20, 10, 6),
      stereometria: topic(20, 0, 0),
    }
    expect(examForecast({ topics })).toEqual({ forecast: { low: 47, high: 77 } })
  })

  it('nie wychodzi poza 0 i 100%', () => {
    expect(examForecast({ topics: { a: topic(10, 25, 25) } }).forecast).toEqual({
      low: 90,
      high: 100,
    })
    expect(examForecast({ topics: { a: topic(10, 25, 0) } }).forecast).toEqual({ low: 0, high: 10 })
  })

  it('przy małej liczbie zadań albo tematów mówi, czego brakuje', () => {
    expect(examForecast({ topics: { a: topic(10, 13, 9) } })).toEqual({
      forecastMissing: 'Zrób jeszcze 12 zadań, żeby zobaczyć prognozę.',
    })
    const narrow = examForecast({ topics: { a: topic(20, 30, 20), b: topic(80, 0, 0) } })
    expect(narrow.forecast).toBeUndefined()
    expect(narrow.forecastMissing).toContain('dają 20% punktów')
  })
})

describe('student statistics', () => {
  const topic = { total: 10, done: 4, due: 2, recent: { attempts: 6, correct: 3 } }

  function backend(recentScore: number | null) {
    const answers: Record<string, unknown> = {
      '/api/profile/stats/matura-podstawowa': {
        today: '2026-11-09',
        days: [0, 3, 5],
        recent_score: recentScore,
        reviews_ahead: [2, 1],
        overdue: 1,
        badges: { solved: true, recovered: false, sheet: false, reviews: true },
      },
      '/api/practice/progress/matura-podstawowa': {
        topics: { logarytmy: topic },
        last_station: 'logarytmy',
      },
      '/api/sheets/matura-podstawowa/rozwiazane': [
        {
          id: 5,
          source: 'Maj',
          year: 2026,
          month: 5,
          formula: 2023,
          points: 32,
          max_points: 50,
          finished_at: '2026-11-08T12:00:00Z',
          used_seconds: 7200,
        },
      ],
    }
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => new Response(JSON.stringify(answers[url]), { status: 200 })),
    )
  }

  afterEach(() => {
    vi.unstubAllGlobals()
    profile.value = null
  })

  it('combine the backend numbers with the map progress', async () => {
    backend(0.75)
    profile.value = {
      exam_year: 2027,
      exam_dates: { 'matura-podstawowa': '2027-05-05', 'matura-rozszerzona': '2027-05-11' },
    } as Profile

    const { stats, loaded } = useStudentStats(() => 'matura-podstawowa')
    await flushPromises()

    expect(loaded.value).toBe(true)
    expect(stats.value).toMatchObject({
      today: '2026-11-09',
      examDate: '2027-05-05',
      days: [0, 3, 5],
      recentScore: 0.75,
      reviewsAhead: [2, 1],
      overdue: 1,
      sheets: [{ name: 'Maj 2026', date: '2026-11-08', percent: 64 }],
    })
    expect(stats.value!.forecast).toBeUndefined()
    expect(stats.value!.forecastMissing).toBe('Zrób jeszcze 19 zadań, żeby zobaczyć prognozę.')
    expect(stats.value!.states.learning).toBe(1)
  })

  it('stay empty before the first solved task', async () => {
    backend(null)
    profile.value = {
      exam_year: 2027,
      exam_dates: { 'matura-podstawowa': '2027-05-05', 'matura-rozszerzona': '2027-05-11' },
    } as Profile

    const { stats, loaded } = useStudentStats(() => 'matura-podstawowa')
    await flushPromises()

    expect(loaded.value).toBe(true)
    expect(stats.value).toBeNull()
  })
})
