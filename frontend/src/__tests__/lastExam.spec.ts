import { afterEach, expect, it, vi } from 'vitest'

afterEach(() => vi.restoreAllMocks())

it('działa, gdy przeglądarka nie pozwala niczego zapisywać', async () => {
  const blocked = () => {
    throw new DOMException('zablokowane', 'SecurityError')
  }
  vi.spyOn(Storage.prototype, 'getItem').mockImplementation(blocked)
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(blocked)
  vi.resetModules()

  const { lastExam, rememberExam } = await import('@/lastExam')
  expect(lastExam.value).toBeNull()

  rememberExam('e8')
  expect(lastExam.value).toBe('e8')
})
