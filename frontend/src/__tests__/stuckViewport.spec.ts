import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { releaseStuckViewport } from '@/stuckViewport'

function viewport(offsetTop: number, scale = 1) {
  vi.stubGlobal('visualViewport', { offsetTop, scale })
}

describe('releaseStuckViewport', () => {
  const scrollTo = vi.fn<(options: ScrollToOptions) => void>()

  beforeEach(() => {
    scrollTo.mockClear()
    vi.stubGlobal('scrollTo', scrollTo)
    vi.stubGlobal('requestAnimationFrame', (run: () => void) => run())
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    document.body.innerHTML = ''
  })

  it('moves the page by a pixel and back when the window stays shifted', () => {
    viewport(57)
    releaseStuckViewport()
    expect(scrollTo.mock.calls.map(([options]) => options.top)).toEqual([1, 0])
    expect(document.documentElement.style.minHeight).toBe('')
  })

  it('leaves the page alone when nothing is shifted or the student zooms in', () => {
    viewport(0)
    releaseStuckViewport()
    viewport(57, 2)
    releaseStuckViewport()
    expect(scrollTo).not.toHaveBeenCalled()
  })

  it('waits until the student stops typing', () => {
    document.body.innerHTML = '<input />'
    document.querySelector('input')!.focus()
    viewport(57)
    releaseStuckViewport()
    expect(scrollTo).not.toHaveBeenCalled()
  })
})
