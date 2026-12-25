import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'
import type { Exam } from '@/config/exams'
import { profile, type Profile } from '@/profile'
import { examForecast, useStudentStats } from '@/stats/stats'

const topic = (points: number, attempts: number) => ({
  total: 60,
  points,
  done: attempts,
  due: 0,
  recent: { attempts, correct: attempts },
})

describe('czego brakuje do prognozy', () => {
  it('z tematu liczy się 20 ostatnich zadań, więc dalej prosi o inne tematy', () => {
    const topics = { planimetria: topic(10, 20), ciągi: topic(90, 0) }
    expect(examForecast({ topics }).forecastMissing).toBe(
      'Zrób jeszcze 5 zadań z innych tematów, żeby zobaczyć prognozę.',
    )
  })

  it('prawie połowa punktów nie jest zaokrąglana do połowy', () => {
    const topics = { a: topic(249, 20), b: topic(249, 10), c: topic(502, 0) }
    expect(examForecast({ topics }).forecastMissing).toContain('dają 49% punktów')
  })
})

describe('statystyki ucznia', () => {
  const stats = (today: string) => ({
    today,
    days: [1],
    recent_score: 1,
    reviews_ahead: [0],
    overdue: 0,
    badges: { solved: true, recovered: false, sheet: false, reviews: false },
  })
  const answer = (url: string): object => {
    if (url.includes('/profile/stats/'))
      return stats(url.endsWith('e8') ? '2026-12-08' : '2026-12-05')
    return url.endsWith('/rozwiazane') ? [] : { topics: {}, last_station: null }
  }

  beforeEach(() => {
    profile.value = { exam_year: 2027, exam_dates: {} } as Profile
  })
  afterEach(() => {
    vi.unstubAllGlobals()
    profile.value = null
  })

  it('spóźniona odpowiedź nie zastępuje statystyk wybranego później egzaminu', async () => {
    let release = () => {}
    const slow = new Promise<void>((resolve) => (release = resolve))
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (url.includes('matura-podstawowa')) await slow
        return new Response(JSON.stringify(answer(url)))
      }),
    )
    const exam = ref<Exam['id']>('matura-podstawowa')
    const { stats: shown } = useStudentStats(() => exam.value)
    exam.value = 'e8'
    await flushPromises()
    release()
    await flushPromises()

    expect(shown.value?.examId).toBe('e8')
  })

  it('awaria serwera to nie to samo co brak zadań, a ponowna próba wczytuje statystyki', async () => {
    const broken = async () => new Response('{}', { status: 500 })
    vi.stubGlobal('fetch', broken)
    const { stats: shown, loaded, offline, load } = useStudentStats(() => 'e8')
    await flushPromises()
    expect([shown.value, loaded.value, offline.value]).toEqual([null, false, true])

    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => new Response(JSON.stringify(answer(url)))),
    )
    await load()
    expect([shown.value?.examId, loaded.value, offline.value]).toEqual(['e8', true, false])
  })
})
