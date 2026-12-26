import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import SheetView from '../SheetView.vue'
import AiTutor from '@/components/task/AiTutor.vue'
import AnswerInput from '@/components/task/AnswerInput.vue'
import PhotoAnswer from '@/components/task/PhotoAnswer.vue'
import {
  loadProgress,
  saveProgress,
  startProgress,
  type CheckedTask,
  type Sheet,
} from '@/sheets'

vi.mock('@/mathKeyboard', () => ({ loadMathLive: () => Promise.resolve() }))

const EXAM = 'matura-podstawowa'
const KEY = 'zestaw-2-dom'
const common = {
  exam: EXAM,
  topic: 'logarytmy',
  topic_name: 'Logarytmy',
  topic_number: 3,
  number_in_topic: 1,
  source: 'Maj',
  year: 2026,
  formula: 2023,
  subnumber: null,
  content: 'Treść',
  connector: null,
  figures: null,
  studied: false,
}
const sheet: Sheet = {
  key: KEY,
  title: 'Maj + grudzień 2026',
  source: 'Maj',
  year: 2026,
  month: 5,
  formula: 2023,
  minutes: 180,
  points: 50,
  full_points: 50,
  missing: [],
  tasks: [
    {
      ...common,
      id: 1,
      number: 1,
      max_points: 1,
      answer_format: 'wielokrotny-wybor',
      choices: { A: '1', B: '2', C: '3', D: '4' },
    },
    { ...common, id: 2, number: 2, max_points: 2, answer_format: 'otwarte', choices: null, results: [] },
  ],
}

let sent: { url: string; body: unknown }[]
let saved: unknown[]
let unfinished: unknown
let served: Sheet

function answer(body: unknown) {
  return new Response(JSON.stringify(body))
}

async function open(key = KEY) {
  const page = { template: '<div />' }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: page },
      { path: '/:exam', name: 'sheets', component: page },
      { path: '/:exam/sprawdzajace', name: 'check-sheets', component: page },
      { path: '/:exam/wyniki/:id', name: 'sheet-result', component: page },
    ],
  })
  const view = mount(SheetView, {
    props: { exam: EXAM, sheetKey: key },
    global: { plugins: [router], stubs: { AiTutor: true, AiFeedback: true, MathText: true, TaskWhiteboard: true } },
  })
  await flushPromises()
  const button = (name: string) => view.findAll('button').find((item) => item.text() === name)
  return { view, button, router }
}

beforeEach(() => {
  localStorage.clear()
  sent = []
  saved = []
  unfinished = null
  served = sheet
  vi.stubGlobal('scrollTo', vi.fn<typeof window.scrollTo>())
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof fetch>(async (url, options) => {
      if (String(url).endsWith('/ai-solution')) {
        return new Response('event: delta\ndata: {"text":"Obliczenia"}\n\nevent: done\ndata: {"request_id":7}\n\n')
      }
      if (!options?.body) return answer(String(url).endsWith('/rozpoczete') ? unfinished : served)
      const body = JSON.parse(options.body as string)
      if (String(url).endsWith('/read')) return answer({ latex: body.text })
      if (String(url).endsWith('/odpowiedzi')) {
        saved.push(body)
        return answer({ attempt_id: 9 })
      }
      sent.push({ url: String(url), body })
      if (String(url).endsWith(KEY)) return answer({ id: 9 })
      const open = body.answer.task_id === 2
      return answer({
        attempt_id: 9,
        id: open ? 22 : 21,
        points: open || body.answer.answer === 'B' ? 1 : 0,
        max_points: open ? 2 : 1,
        answer: open ? 'dowód' : 'B',
        ...(body.image && {
          photo: true,
          explanation: 'Brakuje wniosku.',
          reading: 'n(n+1)',
          request_id: 5,
        }),
      })
    }),
  )
})

it('sprawdza zadanie i blokuje jego odpowiedź, także po powrocie do arkusza', async () => {
  const { view, button } = await open()
  await button('Zacznij arkusz')!.trigger('click')
  expect(button('Sprawdź odpowiedź')!.attributes('disabled')).toBeDefined()

  const choices = () => view.findAll('.sheet-task__choice')
  await choices()[0]!.trigger('click')
  await button('Sprawdź odpowiedź')!.trigger('click')
  await flushPromises()

  expect(view.findAll('.sheet__stat').map((item) => item.text()).slice(0, 2)).toEqual([
    'Zrobione2%1 z 50 pkt',
    'Poprawne0%0 z 1 pkt',
  ])
  expect(sent[0]!.url).toBe(`/api/sheets/${EXAM}/${KEY}/sprawdz`)
  expect(sent[0]!.body).toMatchObject({ answer: { task_id: 1, answer: 'A' } })
  expect(view.text()).toContain('Źle. Poprawna odpowiedź: B')
  expect(view.findAll('.sheet__number').map((item) => item.attributes('title'))).toEqual([
    'źle',
    undefined,
  ])
  expect(choices().every((item) => item.attributes('disabled') !== undefined)).toBe(true)
  expect(button('Sprawdź odpowiedź')).toBeUndefined()
  view.unmount()

  const again = await open()
  await again.button('Wznów')!.trigger('click')
  expect(again.view.text()).toContain('Źle. Poprawna odpowiedź: B')
  expect(loadProgress(EXAM, KEY)!.attemptId).toBe(9)
})

it.each([0, 1])('pauza zachowuje sprawdzone zadanie i rozwiązanie (wybór %i)', async (index) => {
  const { view, button } = await open()
  await button('Zacznij arkusz')!.trigger('click')
  await view.findAll('.sheet-task__choice')[index]!.trigger('click')
  await button('Sprawdź odpowiedź')!.trigger('click')
  await flushPromises()
  expect(view.text()).toContain(index ? 'Dobrze' : 'Źle')
  await button('Pokaż rozwiązanie krok po kroku')!.trigger('click')
  await flushPromises()
  await button('Zatrzymaj zegar')!.trigger('click')
  expect(view.find('.sheet-task__choice').exists()).toBe(true)
  expect(view.text()).toContain('Rozwiązanie krok po kroku')
  await button('Następne')!.trigger('click')
  expect(view.text()).not.toContain('Rozwiązanie krok po kroku')
  await button('Zatrzymaj zegar')!.trigger('click')
  expect(button('Poprzednie')).toBeUndefined()
  await button('Wznów')!.trigger('click')
  await button('Poprzednie')!.trigger('click')
  expect(view.text()).toContain('Rozwiązanie krok po kroku')
  view.unmount()
})

it('dowód oddaje się zdjęciem, a ocena konduktora jest ostateczna', async () => {
  const progress = startProgress(sheet.tasks, Date.now())
  progress.current = 1
  progress.attemptId = 9
  saveProgress(EXAM, KEY, progress)
  const { view, button } = await open()
  await button('Wznów')!.trigger('click')

  expect(button('Wyślij odpowiedź')!.attributes('disabled')).toBeDefined()
  const photo = { picture: { image: 'aGVq', image_type: 'image/jpeg' }, preview: 'blob:1' }
  view.getComponent(PhotoAnswer).vm.$emit('update:modelValue', photo)
  await flushPromises()
  // Zdjęcie czeka na wysłanie także po przejściu do innego zadania.
  await button('Poprzednie')!.trigger('click')
  await button('Następne')!.trigger('click')
  await button('Wyślij odpowiedź')!.trigger('click')
  await flushPromises()

  expect(sent[0]!.body).toMatchObject({ attempt_id: 9, answer: { task_id: 2 }, ...photo.picture })
  expect(view.text()).toContain('Częściowo dobrze 1/2 pkt')
  expect(view.html()).toContain('Brakuje wniosku.')
  expect(view.getComponent(AiTutor).props('grading')).toBeNull()
  expect(view.findAll('.sheet__number')[1]!.attributes('title')).toBe('częściowo dobrze')
  expect(loadProgress(EXAM, KEY)!.given[2]!.checked!.photo).toBe(true)
})

it('rozwiązanie opisane na czacie zapisuje się w arkuszu dopiero z oceną', async () => {
  const progress = startProgress(sheet.tasks, Date.now())
  progress.current = 1
  saveProgress(EXAM, KEY, progress)
  const { view, button } = await open()
  await button('Wznów')!.trigger('click')
  const told = [{ role: 'user' as const, content: 'n(n+1)' }]
  const gradeChat = () => view.getComponent(AiTutor).props('gradeChat')!

  vi.mocked(fetch).mockResolvedValueOnce(answer({ question: 'Skąd wiadomo?' }))
  expect(await gradeChat()(told)).toEqual({ question: 'Skąd wiadomo?' })
  expect(loadProgress(EXAM, KEY)!.given[2]!.checked).toBeUndefined()

  vi.mocked(fetch).mockResolvedValueOnce(
    answer({ attempt_id: 9, id: 22, points: 2, max_points: 2, answer: 'dowód', chat: true }),
  )
  await gradeChat()(told)
  await flushPromises()

  const body = JSON.parse(vi.mocked(fetch).mock.lastCall![1]!.body as string)
  expect(body).toMatchObject({ messages: told, answer: { task_id: 2 } })
  expect(loadProgress(EXAM, KEY)!.attemptId).toBe(9)
  expect(view.text()).toContain('Twoja odpowiedź to opis rozwiązania na czacie.')
  expect(view.getComponent(AiTutor).props('gradeChat')).toBeNull()
})

it('bez zapisu w przeglądarce wczytuje rozpoczęty arkusz z serwera', async () => {
  unfinished = {
    attempt_id: 9,
    started_at: '2026-12-19T10:00:00Z',
    last_at: '2026-12-19T12:00:00Z',
    solutions: [
      {
        task_id: 1,
        answer: 'A',
        answers: null,
        seconds: 60,
        checked: { id: 21, points: 0, max_points: 1, answer: 'B' },
      },
    ],
  }
  const { view, button } = await open()
  expect(view.text()).toContain('Zrobione zadania: 1 z 2, ostatnio 19 grudnia 2026.')

  await button('Dokończ')!.trigger('click')
  expect(view.find('.sheet__clock').text()).toContain('2:59:00')
  expect(view.find('.sheet__meta').text()).toContain('Zadanie 2')
  await view.findAll('.sheet__number')[0]!.trigger('click')
  expect(view.text()).toContain('Źle. Poprawna odpowiedź: B')
  expect(loadProgress(EXAM, KEY)!.attemptId).toBe(9)
})

it('zaznaczona odpowiedź wraca z serwera do zmiany', async () => {
  unfinished = {
    attempt_id: 9,
    started_at: '2026-12-19T10:00:00Z',
    last_at: '2026-12-19T12:00:00Z',
    solutions: [
      { task_id: 1, answer: 'A', answers: null, seconds: 60, checked: null },
      { task_id: 2, answer: null, answers: [], seconds: 30, checked: null },
    ],
  }
  const { view, button } = await open()
  expect(view.text()).toContain('Zrobione zadania: 1 z 2')

  await button('Dokończ')!.trigger('click')
  expect(view.find('.sheet__clock').text()).toContain('2:58:30')
  await button('Poprzednie')!.trigger('click')
  expect(view.findAll('.sheet-task__choice')[1]!.attributes('disabled')).toBeUndefined()
  expect(button('Sprawdź odpowiedź')!.attributes('disabled')).toBeUndefined()
})

it('zaznaczone odpowiedzi zapisuje na serwerze przy zmianie zadania i przy wyjściu', async () => {
  const { view, button } = await open()
  await button('Zacznij arkusz')!.trigger('click')
  await button('Następne')!.trigger('click')
  await flushPromises()
  expect(saved).toEqual([])

  const bar = () => view.get('[role=progressbar]').attributes('aria-valuenow')
  expect(bar()).toBe('0')
  await button('Poprzednie')!.trigger('click')
  await view.findAll('.sheet-task__choice')[0]!.trigger('click')
  expect(bar()).toBe('2')
  await button('Następne')!.trigger('click')
  await flushPromises()
  expect(saved).toHaveLength(1)
  expect(saved[0]).toMatchObject({ answers: [{ task_id: 1, answer: 'A' }, { task_id: 2 }] })
  expect(loadProgress(EXAM, KEY)!.attemptId).toBe(9)

  view.unmount()
  expect(saved).toHaveLength(2)
  expect(saved[1]).toMatchObject({ attempt_id: 9 })
  expect(sent).toEqual([])
})

it('na ostatnim zadaniu zamiast „Następne” jest „Oddaj arkusz”', async () => {
  Element.prototype.scrollIntoView = vi.fn<typeof Element.prototype.scrollIntoView>()
  const { view, button, router } = await open()
  await button('Zacznij arkusz')!.trigger('click')
  await button('Następne')!.trigger('click')

  expect(button('Następne')).toBeUndefined()
  const buttons = view.findAll('button').filter((item) => item.text() === 'Oddaj arkusz')
  expect(buttons).toHaveLength(1)
  await buttons[0]!.trigger('click')
  expect(view.text()).toContain('Bez odpowiedzi: 1, 2.')
  await button('Oddaj')!.trigger('click')
  await flushPromises()
  expect(router.currentRoute.value.name).toBe('sheet-result')
})

it('oddaje się sam, gdy wszystkie zadania są sprawdzone', async () => {
  const progress = startProgress(sheet.tasks, Date.now())
  progress.given[2]!.checked = { id: 22, points: 2, max_points: 2, answer: 'dowód' } as CheckedTask
  saveProgress(EXAM, KEY, progress)
  const { view, button, router } = await open()
  await button('Wznów')!.trigger('click')
  await view.findAll('.sheet-task__choice')[0]!.trigger('click')
  await button('Sprawdź odpowiedź')!.trigger('click')
  await flushPromises()

  expect(sent.map((item) => item.url)).toEqual([
    `/api/sheets/${EXAM}/${KEY}/sprawdz`,
    `/api/sheets/${EXAM}/${KEY}`,
  ])
  expect(router.currentRoute.value.name).toBe('sheet-result')
  expect(loadProgress(EXAM, KEY)).toBeNull()
})

it('po wyjściu w trakcie sprawdzania nie przenosi ucznia na wynik', async () => {
  const progress = startProgress(sheet.tasks, Date.now())
  progress.given[2]!.checked = { id: 22, points: 2, max_points: 2, answer: 'dowód' } as CheckedTask
  saveProgress(EXAM, KEY, progress)
  const { view, button, router } = await open()
  await button('Wznów')!.trigger('click')
  await view.findAll('.sheet-task__choice')[0]!.trigger('click')
  await button('Sprawdź odpowiedź')!.trigger('click')
  view.unmount()
  await flushPromises()

  expect(sent).toHaveLength(1)
  expect(router.currentRoute.value.name).not.toBe('sheet-result')
})

describe('zostawiony arkusz', () => {
  const MINUTE = 60_000
  beforeEach(() => void vi.useFakeTimers({ now: Date.parse('2026-12-19T10:00:00Z') }))
  afterEach(() => void vi.useRealTimers())

  function hide(hidden: boolean) {
    vi.spyOn(document, 'hidden', 'get').mockReturnValue(hidden)
    document.dispatchEvent(new Event('visibilitychange'))
  }

  it('zablokowany telefon zatrzymuje zegar, a po powrocie zadanie jest od razu na ekranie', async () => {
    const { view, button } = await open()
    await button('Zacznij arkusz')!.trigger('click')
    vi.advanceTimersByTime(2 * MINUTE)
    hide(true)
    vi.advanceTimersByTime(300 * MINUTE)
    hide(false)
    await flushPromises()

    expect(view.find('.sheet-task').exists()).toBe(true)
    expect(view.find('.sheet__clock').text()).toContain('2:58:00')
    view.unmount()
  })

  it('po pół godziny bez ruchu cofa zegar, a uczeń może doliczyć ten czas', async () => {
    const { view, button } = await open()
    await button('Zacznij arkusz')!.trigger('click')
    vi.advanceTimersByTime(5 * MINUTE)
    document.dispatchEvent(new Event('pointerdown'))
    vi.advanceTimersByTime(40 * MINUTE)
    await flushPromises()

    expect(view.text()).toContain('zegar cofnął się do ostatniego')
    expect(view.find('.sheet__clock').text()).toContain('2:55:00')
    await button('Dolicz, liczę na kartce')!.trigger('click')
    expect(view.find('.sheet__clock').text()).toContain('2:15:00')
    await button('Następne')!.trigger('click')
    expect(loadProgress(EXAM, KEY)!.given[1]!.seconds).toBe(45 * 60)
    view.unmount()
  })
})

function withResults(count: number): Sheet {
  const results = Array.from({ length: count }, () => ({ kind: 'liczba' as const }))
  return { ...sheet, tasks: [{ ...sheet.tasks[1]!, results }, sheet.tasks[0]!] }
}

it('oddaje wynik wpisany tuż przed przejściem do następnego zadania', async () => {
  served = withResults(1)
  const { view, button } = await open()
  await button('Zacznij arkusz')!.trigger('click')
  view.getComponent(AnswerInput).vm.$emit('update:modelValue', '5')
  await flushPromises()
  await button('Następne')!.trigger('click')
  await button('Oddaj arkusz')!.trigger('click')
  await button('Oddaj')!.trigger('click')
  await flushPromises()

  const { body } = sent.find(({ url }) => url.endsWith(KEY))!
  expect(body).toMatchObject({ answers: [{ task_id: 2, answers: ['5'] }, { task_id: 1 }] })
})

it('zadanie poprawione w trakcie arkusza traci stare wpisy, a reszta arkusza zostaje', async () => {
  const before = withResults(2)
  const progress = startProgress(before.tasks, Date.now())
  progress.given[2] = { answer: '', answers: ['1', '2'], readable: [true, true], seconds: 40 }
  progress.given[1]!.answer = 'B'
  saveProgress(EXAM, KEY, progress)
  served = withResults(1)
  const { button } = await open()
  await button('Wznów')!.trigger('click')
  await button('Oddaj arkusz')!.trigger('click')
  await button('Oddaj')!.trigger('click')
  await flushPromises()

  const { body } = sent.find(({ url }) => url.endsWith(KEY))!
  expect(body).toMatchObject({
    answers: [
      { task_id: 2, answers: [''], seconds: 40 },
      { task_id: 1, answer: 'B' },
    ],
  })
})

it('pokazuje, ile zadań jest z tematów już przerabianych, a ile z nowych', async () => {
  sheet.tasks[0]!.studied = true
  const { view, button } = await open()
  sheet.tasks[0]!.studied = false

  expect(view.text()).toContain('★ 1 zadanie z tematów już przerabianych, 1 z nowych.')
  await button('Zacznij arkusz')!.trigger('click')
  expect(view.findAll('.sheet__number--studied').map((item) => item.text())).toEqual(['1'])
})
