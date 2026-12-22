import { describe, expect, it } from 'vitest'
import {
  SECTIONS,
  drawCalculation,
  formatNumber,
  isCorrect,
  solve,
  type Decimal,
  type Operator,
} from '@/writtenCalculation'

function number(text: string): Decimal {
  const [whole, fraction = ''] = text.split(',')
  return { value: Number(whole + fraction), places: fraction.length }
}

const calculation = (text: string) => {
  const [first, operator, ...rest] = text.split(' ')
  const numbers = [first!, ...rest.filter((part) => part !== operator)].map(number)
  return { operator: operator as Operator, numbers }
}

// Stałe ziarno: te same przykłady przy każdym uruchomieniu.
function seeded(seed: number) {
  return () => {
    seed = (seed * 48271) % 2147483647
    return seed / 2147483647
  }
}

describe('solve', () => {
  it.each([
    ['48376 + 7859', '56\u00a0235'],
    ['27 + 9,46 + 0,5', '36,96'],
    ['30004 − 8761', '21\u00a0243'],
    ['16 − 7,283', '8,717'],
    ['42,1 − 41,35', '0,75'],
    ['607 · 408', '247\u00a0656'],
    ['7,5 · 1,6', '12'],
    ['0,03 · 0,4', '0,012'],
    ['7236 : 36', '201'],
    ['5 : 8', '0,625'],
    ['2,5 : 6', '0,41(6)'],
    ['4 : 0,3', '13,(3)'],
    ['1 : 1,1', '0,(90)'],
    ['1,44 : 0,6', '2,4'],
  ])('%s = %s', (text, result) => {
    expect(solve(calculation(text))).toBe(result)
  })
})

describe('isCorrect', () => {
  it('accepts the same number written differently', () => {
    expect(isCorrect(calculation('7,5 · 5'), '37.50')).toBe(true)
    expect(isCorrect(calculation('30004 − 8761'), '21 243')).toBe(true)
    expect(isCorrect(calculation('4 : 3'), '1,(33)')).toBe(true)
    expect(isCorrect(calculation('4 : 3'), '1,3(3)')).toBe(true)
  })

  it('does not accept a rounded period', () => {
    expect(isCorrect(calculation('4 : 3'), '1,33')).toBe(false)
  })

  it('tells when the answer is not a number', () => {
    expect(isCorrect(calculation('4 : 3'), 'nie wiem')).toBeNull()
    expect(isCorrect(calculation('4 : 3'), '1,')).toBeNull()
  })
})

describe.each(SECTIONS)('section $id', (section) => {
  const random = seeded(section.id.charCodeAt(0))
  const drawn = Array.from({ length: 300 }, () => drawCalculation(section, random))

  it('draws calculations with a readable, positive result', () => {
    for (const item of drawn) {
      expect(isCorrect(item, solve(item))).toBe(true)
      expect(solve(item)).not.toMatch(/^0$|-|NaN/)
      expect(solve(item).length).toBeLessThan(13)
    }
  })

  it('keeps every number in range of exact integers', () => {
    for (const { numbers } of drawn) {
      for (const { value } of numbers) expect(Number.isSafeInteger(value)).toBe(true)
    }
  })

  it('has fractions exactly where the title says so', () => {
    const hasFraction = (item: Decimal) => formatNumber(item).includes(',')
    const some = drawn.some(({ numbers }) => numbers.some(hasFraction))
    expect(some).toBe(section.title !== 'naturalne')
    const byFraction = drawn.every(({ numbers }) => hasFraction(numbers[1]!))
    expect(section.id !== 'J' || byFraction).toBe(true)
  })

  it('has periodic results only in division', () => {
    const periodic = drawn.filter((item) => solve(item).includes('(')).length
    expect(periodic > 20).toBe(section.group === 'Dzielenie')
    expect(periodic === 0).toBe(section.group !== 'Dzielenie')
  })
})
