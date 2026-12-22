import { describe, expect, it } from 'vitest'

import { firstStop, lineColor, pointsToGain, type TopicResult } from '@/diagnostic'
import { BASIC_MAP } from '@/maps'

const row = (topic: string, result: TopicResult['result'], exam_points: number): TopicResult => ({
  topic,
  result,
  exam_points,
  answer: 'A',
})

describe('diagnostic result', () => {
  it('counts wrong and unknown topics as points to gain and starts from the first of them', () => {
    const results = [
      row('statystyka', 'dobrze', 2.6),
      row('geometria-analityczna', 'zle', 3.1),
      row('planimetria', 'nie-wiem', 4.4),
    ]
    expect(pointsToGain(results)).toBe(8)
    expect(firstStop(results)).toBe('geometria-analityczna')
  })

  it('has nothing to gain when everything is right', () => {
    const results = [row('ciagi', 'dobrze', 4.6)]
    expect(pointsToGain(results)).toBe(0)
    expect(firstStop(results)).toBeNull()
  })

  it('takes the colour of the topic from its line on the map', () => {
    expect(lineColor(BASIC_MAP, 'statystyka')).toBe('var(--line-3)')
    expect(lineColor(BASIC_MAP, 'planimetria')).toBe('var(--line-4)')
  })
})
