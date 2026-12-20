import { afterEach, describe, expect, it, vi } from 'vitest'
import { savedPassword, tryPassword } from '@/access'

function answer(status: number, body?: unknown) {
  const text = body === undefined ? null : JSON.stringify(body)
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(text, { status })))
}

afterEach(() => {
  vi.unstubAllGlobals()
  localStorage.clear()
})

describe('tryPassword', () => {
  it('saves a panel password accepted by the backend', async () => {
    answer(204)

    await expect(tryPassword('sekret')).resolves.toBeNull()
    expect(fetch).toHaveBeenCalledWith('/api/panel/access', {
      credentials: 'include',
      headers: { Authorization: 'Bearer sekret' },
    })
    expect(savedPassword()).toBe('sekret')
  })

  it.each([
    [401, 'Złe hasło panelu.'],
    [403, 'Zaloguj się na konto z rolą administratora.'],
  ])('returns the reason of a refusal with status %i', async (status, reason) => {
    answer(status, { detail: [reason] })

    await expect(tryPassword('zle')).resolves.toBe(reason)
    expect(savedPassword()).toBeNull()
  })

  it('fails when the backend has a problem', async () => {
    answer(500)

    await expect(tryPassword('sekret')).rejects.toThrow('backend odpowiedział kodem 500')
    expect(savedPassword()).toBeNull()
  })
})
