import { describe, it, expect } from 'vitest'

import { BASIC_MAP, E8_MAP } from '@/maps'
import { dueTotal, nextStep } from '@/maps/nextStep'
import type { MapProgress } from '@/maps/types'

function progress(dues: number[], lastStation?: string): MapProgress<string> {
  const topics = Object.fromEntries(
    dues.map((due, index) => [
      `topic-${index}`,
      { total: 20, done: 10, due, recent: { attempts: 10, correct: 7 } },
    ]),
  )
  return { topics, lastStation }
}

describe('dueTotal', () => {
  it('adds up the reviews waiting in every topic', () => {
    expect(dueTotal(undefined)).toBe(0)
    expect(dueTotal(progress([3, 0, 9]))).toBe(12)
  })
})

describe('nextStep', () => {
  it('starts a new student with the diagnostic sheet', () => {
    expect(nextStep(BASIC_MAP, undefined, true)).toEqual({ kind: 'diagnostic' })
    expect(nextStep(BASIC_MAP, { topics: {} }, true)).toEqual({ kind: 'diagnostic' })
  })

  it('does not send back a student who has already solved some tasks', () => {
    expect(nextStep(BASIC_MAP, progress([5]), true)).toEqual({ kind: 'reviews', count: 5 })
  })

  it('sends the student to reviews when some are waiting', () => {
    expect(nextStep(BASIC_MAP, progress([3, 9]), false)).toEqual({
      kind: 'reviews',
      count: 12,
    })
  })

  it('continues the last topic when nothing waits', () => {
    expect(nextStep(BASIC_MAP, progress([0], 'wielomiany'), false)).toEqual({
      kind: 'continue',
      stationId: 'wielomiany',
    })
  })

  it('suggests the start of the map when the student has not started any topic', () => {
    expect(nextStep(BASIC_MAP, progress([]), false)).toEqual({
      kind: 'continue',
      stationId: 'logarytmy',
    })
    expect(nextStep(E8_MAP, progress([]), false)).toEqual({
      kind: 'continue',
      stationId: 'ulamki',
    })
  })

  it('goes on with the plan when no topic is started or the last one is finished', () => {
    const next = (value: MapProgress<string>) => nextStep(BASIC_MAP, value, false, 'procenty')
    const planned = { kind: 'continue', stationId: 'procenty' }
    expect(next(progress([]))).toEqual(planned)
    const last = progress([0], 'topic-0')
    expect(next(last)).toEqual({ kind: 'continue', stationId: 'topic-0' })
    last.topics['topic-0']!.done = 20
    expect(next(last)).toEqual(planned)
  })

  it('leaves a started topic only when it is outside the easy ones', () => {
    const next = (only: string[]) =>
      nextStep(BASIC_MAP, progress([0], 'topic-0'), false, 'wykresy', only)
    expect(next(['wykresy', 'ciagi'])).toEqual({ kind: 'continue', stationId: 'wykresy' })
    expect(next(['wykresy', 'topic-0'])).toEqual({ kind: 'continue', stationId: 'topic-0' })
  })
})
