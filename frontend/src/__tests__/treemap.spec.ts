import { describe, expect, it } from 'vitest'
import { treemap } from '@/treemap'

const VALUES = [10, 8.9, 8, 6.1, 5.4, 4.1, 3.6, 2.9, 1.3, 0.9]

describe('treemap', () => {
  it.each([
    [340, 520],
    [640, 420],
  ])('pola w prostokącie %i na %i są proporcjonalne do wartości', (width, height) => {
    const total = VALUES.reduce((sum, value) => sum + value, 0)
    treemap(VALUES, width, height).forEach((tile, index) => {
      expect(tile.width * tile.height).toBeCloseTo((VALUES[index]! / total) * width * height)
    })
  })

  it('pola nie wychodzą poza prostokąt i nie zachodzą na siebie', () => {
    const tiles = treemap(VALUES, 340, 520)
    for (const tile of tiles) {
      expect(tile.x + tile.width).toBeLessThanOrEqual(340.001)
      expect(tile.y + tile.height).toBeLessThanOrEqual(520.001)
    }
    tiles.forEach((a, index) => {
      for (const b of tiles.slice(index + 1)) {
        const width = Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x)
        const height = Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y)
        expect(Math.min(width, height)).toBeLessThan(0.001)
      }
    })
  })

  it('cztery równe wartości dzielą kwadrat na cztery kwadraty', () => {
    expect(treemap([1, 1, 1, 1], 100, 100)).toEqual([
      { x: 0, y: 0, width: 50, height: 50 },
      { x: 0, y: 50, width: 50, height: 50 },
      { x: 50, y: 0, width: 50, height: 50 },
      { x: 50, y: 50, width: 50, height: 50 },
    ])
  })

  it('jedna wartość zajmuje cały prostokąt', () => {
    expect(treemap([3], 340, 520)).toEqual([{ x: 0, y: 0, width: 340, height: 520 }])
  })
})
