import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import ReviewsAhead from '../ReviewsAhead.vue'

function todayText(today: number, overdue: number) {
  const chart = mount(ReviewsAhead, {
    props: { reviews: [today, 4, 0], overdue, limit: 20, today: '2026-12-25', width: 600 },
  })
  return chart.find('text').text()
}

describe('ReviewsAhead', () => {
  it('nie podaje więcej zaległych, niż przyjdzie dziś powtórek', () => {
    expect(todayText(83, 80)).toBe('Dziś 20, w tym 20 zaległych')
  })

  it('poniżej limitu podaje wszystkie zaległe', () => {
    expect(todayText(9, 2)).toBe('Dziś 9, w tym 2 zaległe')
    expect(todayText(9, 0)).toBe('Dziś 9')
  })
})
