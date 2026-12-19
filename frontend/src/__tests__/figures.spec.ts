import { describe, expect, it } from 'vitest'
import {
  clearestSpot,
  coordinatePlaneSpan,
  distanceToBox,
  emptyDirection,
  numberLineRange,
  spotsBeside,
  throughPoints,
  type Line,
} from '@/figures'

describe('numberLineRange', () => {
  it('gives all number lines of a task one range, three ticks beyond the outermost numbers', () => {
    const range = numberLineRange([
      { type: 'os-liczbowa', labels: [0, 1, 3], intervals: [{ to: 3, to_closed: true }] },
      { type: 'os-liczbowa', labels: [-9, 0, 1], intervals: [{ from: -9 }] },
      { type: 'nieznany' },
    ])

    expect(range).toEqual({ min: -12, max: 6 })
  })

  it('centers a number line without numbers on zero', () => {
    expect(numberLineRange([{ type: 'os-liczbowa' }])).toEqual({ min: -3, max: 3 })
  })
})

describe('throughPoints', () => {
  it('gives the line through two points and the parabola through three', () => {
    const line = throughPoints([
      [-2, 0],
      [0, -4],
    ])
    const parabola = throughPoints([
      [-1, 9],
      [0, 8],
      [2, 0],
    ])

    expect(line(1)).toBeCloseTo(-6)
    expect(parabola(-4)).toBeCloseTo(0)
    expect(parabola(-1)).toBeCloseTo(9)
  })
})

describe('emptyDirection', () => {
  const right: Line = [
    [0, 0],
    [10, 0],
  ]
  const up: Line = [
    [0, 0],
    [0, -10],
  ]

  it('points to the middle of the widest gap between the lines at a vertex', () => {
    expect(emptyDirection([0, 0], [5, -5], [right, up])).toBeCloseTo((3 * Math.PI) / 4)
  })

  it('points outside the figure when both sides of a line are equally empty', () => {
    const through: Line = [
      [-20, 0],
      [20, 0],
    ]

    expect(Math.sin(emptyDirection([0, 0], [0, -10], [through]))).toBeCloseTo(1)
    expect(Math.sin(emptyDirection([0, 0], [0, 10], [through]))).toBeCloseTo(-1)
  })

  it('points away from the center when no line meets the point', () => {
    expect(emptyDirection([0, 0], [-10, 0], [])).toBeCloseTo(0)
  })
})

describe('clearestSpot', () => {
  it('moves a segment label off another line crossing its middle', () => {
    const middle = spotsBeside([0, 0], [20, 0], [10, -10], 8)
    const crossing: [[number, number], [number, number]] = [
      [10, -20],
      [10, 20],
    ]

    const [x] = clearestSpot(middle, [crossing])

    expect(Math.abs(x - 10)).toBeGreaterThan(2)
  })
})

describe('distanceToBox', () => {
  const box = { at: [0, 0] as [number, number], halfWidth: 10, halfHeight: 5 }

  it('is zero for a line crossing the label, even with both ends far outside it', () => {
    expect(
      distanceToBox(
        [
          [-50, 1],
          [50, -1],
        ],
        box,
      ),
    ).toBe(0)
  })

  it('measures from the label edge, not from its middle', () => {
    expect(
      distanceToBox(
        [
          [13, -20],
          [13, 20],
        ],
        box,
      ),
    ).toBeCloseTo(3)
    expect(
      distanceToBox(
        [
          [-20, 9],
          [20, 9],
        ],
        box,
      ),
    ).toBeCloseTo(4)
  })
})

describe('coordinatePlaneSpan', () => {
  it('takes the widest range of all coordinate planes of a task', () => {
    expect(
      coordinatePlaneSpan([
        { type: 'uklad-wspolrzednych', x: [-4, 4], y: [-4, 4] },
        { type: 'uklad-wspolrzednych', x: [-1, 10], y: [-1, 3] },
        { type: 'nieznany' },
      ]),
    ).toEqual({ x: 11, y: 8 })
  })
})
