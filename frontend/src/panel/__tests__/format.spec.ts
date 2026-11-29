import { describe, expect, it } from 'vitest'
import { formulaNote } from '@/panel/format'

describe('formulaNote', () => {
  it('marks only tasks from the 2015 formula', () => {
    expect(formulaNote({ formula: 2015 })).toBe(', formuła 2015')
    expect(formulaNote({ formula: 2023 })).toBe('')
  })
})
