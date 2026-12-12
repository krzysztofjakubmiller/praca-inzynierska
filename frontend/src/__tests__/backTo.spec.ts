import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Router } from 'vue-router'
import { backTo } from '@/backTo'

function fakeRouter() {
  return {
    resolve: () => ({ fullPath: '/matura-podstawowa/zadania/logarytmy' }),
    back: vi.fn<() => void>(),
    replace: vi.fn<(target: string) => void>(),
  }
}

afterEach(() => window.history.replaceState(null, ''))

describe('backTo', () => {
  it('goes back in history when the previous page is the target', () => {
    window.history.replaceState({ back: '/matura-podstawowa/zadania/logarytmy' }, '')
    const router = fakeRouter()

    backTo(router as unknown as Router, '/matura-podstawowa/zadania/logarytmy')

    expect(router.back).toHaveBeenCalled()
    expect(router.replace).not.toHaveBeenCalled()
  })

  it('replaces the page when the target is not the previous page', () => {
    window.history.replaceState({ back: '/matura-podstawowa' }, '')
    const router = fakeRouter()

    backTo(router as unknown as Router, '/matura-podstawowa/zadania/logarytmy')

    expect(router.replace).toHaveBeenCalledWith('/matura-podstawowa/zadania/logarytmy')
    expect(router.back).not.toHaveBeenCalled()
  })
})
