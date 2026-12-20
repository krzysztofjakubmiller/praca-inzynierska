import { describe, expect, it } from 'vitest'
import type { MapProgress, TopicMap } from '@/maps/types'
import { earnedBadges } from '@/stats/badges'

const station = (name: string) => ({ name, difficulty: 0 as const, description: '' })

const MAP = {
  examId: 'matura-podstawowa',
  graph: {
    stations: { a: station('A'), b: station('B'), c: station('C') },
    lines: [
      { name: 'Pierwsza', color: 'line-1', stations: ['a', 'b'] },
      { name: 'Druga', color: 'line-2', stations: ['b', 'c'] },
    ],
  },
} as unknown as TopicMap

const NOTHING = { solved: false, recovered: false, sheet: false, reviews: false }
const SOLVED = { ...NOTHING, solved: true }

function progress(done: Record<string, [number, number]>): MapProgress<string> {
  return {
    topics: Object.fromEntries(
      Object.entries(done).map(([id, [made, total]]) => [
        id,
        { done: made, total, due: 0, recent: { attempts: 0, correct: 0 } },
      ]),
    ),
  }
}

describe('earnedBadges', () => {
  it('gives nothing for an empty history', () => {
    expect(earnedBadges(MAP, progress({ a: [0, 4], b: [0, 2] }), 0, NOTHING)).toEqual([])
  })

  it.each([
    [{ a: [1, 4], b: [0, 2], c: [0, 2] }, []],
    [{ a: [2, 4], b: [0, 2], c: [0, 2] }, ['pol-trasy']],
    [{ a: [4, 4], b: [0, 2], c: [0, 2] }, ['pol-trasy', 'stacja-zaliczona']],
    [{ a: [4, 4], b: [2, 2], c: [0, 2] }, ['pol-trasy', 'stacja-zaliczona', 'linia-przejechana']],
    [
      { a: [4, 4], b: [2, 2], c: [2, 2] },
      ['pol-trasy', 'stacja-zaliczona', 'linia-przejechana', 'cala-siec'],
    ],
    // Temat bez zadań nie blokuje linii.
    [{ a: [0, 4], b: [0, 0], c: [2, 2] }, ['pol-trasy', 'stacja-zaliczona', 'linia-przejechana']],
  ] as [Record<string, [number, number]>, string[]][])('counts topics %j', (done, badges) => {
    expect(earnedBadges(MAP, progress(done), 0, SOLVED)).toEqual(['pierwszy-kurs', ...badges])
  })

  it('needs reviews for the empty platform and loses it with an overdue one', () => {
    const reviews = { ...SOLVED, reviews: true }
    const half = progress({ a: [2, 4] })
    expect(earnedBadges(MAP, half, 0, reviews)).toContain('pusty-peron')
    expect(earnedBadges(MAP, half, 1, reviews)).not.toContain('pusty-peron')
  })

  it('gives a badge only after the one it waits for', () => {
    const reviews = { ...SOLVED, reviews: true }
    expect(earnedBadges(MAP, progress({ a: [1, 4] }), 0, reviews)).toEqual(['pierwszy-kurs'])
  })

  it('takes the other badges from the backend', () => {
    const facts = { solved: true, recovered: true, sheet: true, reviews: false }
    expect(earnedBadges(MAP, progress({}), 0, facts)).toEqual([
      'pierwszy-kurs',
      'druga-proba',
      'caly-arkusz',
    ])
  })
})
