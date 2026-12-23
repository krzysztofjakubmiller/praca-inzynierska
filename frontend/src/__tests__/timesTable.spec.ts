import { beforeEach, describe, expect, it } from 'vitest'
import { afterAnswer, factKey, newDeck, nextFact, saveMisses, savedMisses } from '@/timesTable'

function seeded(seed: number) {
  return () => {
    seed = (seed * 48271) % 2147483647
    return seed / 2147483647
  }
}

beforeEach(() => localStorage.clear())

describe('times table', () => {
  it('draws everything up to 10 · 10 and never the same fact twice in a row', () => {
    const random = seeded(7)
    const seen = new Set<string>()
    let fact = nextFact({}, undefined, random)
    for (let i = 0; i < 2000; i++) {
      const next = nextFact({}, fact, random)
      expect(factKey(next)).not.toBe(factKey(fact))
      seen.add(factKey(next))
      fact = next
    }
    expect(seen.size).toBe(55)
  })

  it('puts every fact into the deck of cards once', () => {
    const deck = newDeck(seeded(5))
    expect(deck).toHaveLength(55)
    expect(new Set(deck.map(factKey)).size).toBe(55)
    expect(deck.some(({ a, b }) => a > b)).toBe(true)
  })

  it('brings a missed fact back more often', () => {
    const count = (misses: Record<string, number>) => {
      const random = seeded(11)
      return Array.from({ length: 3000 }, () =>
        factKey(nextFact(misses, undefined, random)),
      ).filter((key) => key === '7·8').length
    }
    expect(count({ '7·8': 1 })).toBeGreaterThan(4 * count({}))
  })

  it('forgets a miss after a correct answer, in either order', () => {
    const missed = afterAnswer({}, { a: 8, b: 7 }, false)
    expect(missed).toEqual({ '7·8': 1 })
    expect(afterAnswer(missed, { a: 7, b: 8 }, true)).toEqual({})
  })

  it('remembers misses in the browser', () => {
    saveMisses({ '6·9': 2 })
    expect(savedMisses()).toEqual({ '6·9': 2 })
  })
})
