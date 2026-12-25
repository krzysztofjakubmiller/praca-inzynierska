import { afterEach, expect, it, vi } from 'vitest'
import { tutorApi } from '@/tutor'
import { weeklyApi } from '@/weekly'

afterEach(() => {
  vi.unstubAllGlobals()
})

function serverAnswers(answer: () => Promise<Response>) {
  vi.stubGlobal('fetch', vi.fn<typeof fetch>(answer))
}

it('bez internetu pokazuje polski komunikat', async () => {
  serverAnswers(() => Promise.reject(new TypeError('Failed to fetch')))

  await expect(tutorApi.students()).rejects.toThrow('Serwer nie odpowiada.')
  await expect(weeklyApi.report('klucz')).rejects.toThrow('Serwer nie odpowiada.')
})

it('rodzic nie widzi kodu błędu serwera', async () => {
  serverAnswers(async () => new Response('Internal Server Error', { status: 500 }))

  await expect(weeklyApi.report('klucz')).rejects.toThrow('Serwer nie odpowiada.')
})

it('przy złym formacie danych korepetytor nie widzi „[object Object]”', async () => {
  const detail = [{ loc: ['body', 'due_at'], msg: 'Input should be a valid date' }]
  serverAnswers(async () => Response.json({ detail }, { status: 422 }))

  await expect(tutorApi.students()).rejects.toThrow('Sprawdź wpisane dane.')
})

it('komunikat z serwera pokazuje bez zmian', async () => {
  const detail = ['Nie ma takiego ucznia.']
  serverAnswers(async () => Response.json({ detail }, { status: 404 }))

  await expect(tutorApi.students()).rejects.toThrow('Nie ma takiego ucznia.')
})
