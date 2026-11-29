import { describe, expect, it } from 'vitest'
import { solidToPlane } from '@/solid'

describe('solidToPlane', () => {
  it('computes a midpoint that depends on a midpoint listed after it', () => {
    const plane = solidToPlane({
      type: 'bryla',
      solid: 'ostroslup',
      n: 4,
      a: 6,
      h: 5,
      names: ['A', 'B', 'C', 'D', 'S'],
      points: { M: { midpoint: ['C', 'm1'] }, m1: { midpoint: ['C', 'S'] } },
    })

    const [C, S, M] = [plane.points.C!, plane.points.S!, plane.points.M!]
    expect(M[0]).toBeCloseTo(C[0] + (S[0] - C[0]) / 4)
    expect(M[1]).toBeCloseTo(C[1] + (S[1] - C[1]) / 4)
    expect(plane.names).not.toContain('m1')
  })
})
