import { describe, expect, it } from 'vitest'

import { summary, type TopicResult } from '@/diagnostic'
import { BASIC_MAP, EXTENDED_MAP } from '@/maps'

const row = (topic: string, result: TopicResult['result'], exam_points: number): TopicResult => ({
  topic,
  result,
  exam_points,
  answer: 'A',
})

describe('summary', () => {
  it('splits topics by result and starts from the first missed one', () => {
    const results = [
      row('statystyka', 'dobrze', 2.6),
      row('rownania-nierownosci', 'dobrze', 4.1),
      row('geometria-analityczna', 'zle', 3.1),
      row('planimetria', 'nie-wiem', 4.4),
    ]
    expect(summary(results, BASIC_MAP)).toEqual({
      good: 'statystyka, równania i nierówności',
      wrong: 'geometria analityczna',
      unknown: 'planimetria',
      points: 8,
      start: { id: 'geometria-analityczna', name: 'geometria analityczna' },
    })
  })

  it('keeps capital letters inside a topic name', () => {
    expect(summary([row('wzory-vieta', 'dobrze', 5.5)], EXTENDED_MAP).good).toBe('wzory Vieta')
  })

  it('has no starting topic when everything is right', () => {
    const { start, points } = summary([row('ciagi', 'dobrze', 4.6)], BASIC_MAP)
    expect(start).toBeNull()
    expect(points).toBe(0)
  })
})
