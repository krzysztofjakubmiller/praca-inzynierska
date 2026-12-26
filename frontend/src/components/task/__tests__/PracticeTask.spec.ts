import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { defineComponent } from 'vue'
import AiTutor from '../AiTutor.vue'
import PhotoAnswer from '../PhotoAnswer.vue'
import PracticeTask from '../PracticeTask.vue'
import type { PracticeTask as Task } from '@/practice'

// MathLive potrzebuje prawdziwej przeglądarki; tu wystarczą wiersze tekstu w edytorze.
vi.mock('@/mathKeyboard', () => ({
  loadMathLive: () => Promise.resolve(),
  keyboardInside: () => Promise.resolve(),
}))

const TASK: Task = {
  id: 7,
  exam: 'matura-podstawowa',
  topic: 'logarytmy',
  topic_name: 'Logarytmy',
  topic_number: 3,
  number_in_topic: 1,
  source: 'Maj',
  year: 2024,
  formula: 2023,
  number: 5,
  subnumber: null,
  max_points: 1,
  content: 'Liczba $\\log_2 8$ jest równa',
  answer_format: 'wielokrotny-wybor',
  choices: { A: '$1$', B: '$2$', C: '$3$', D: '$4$' },
  connector: null,
  figures: null,
}

// Kolejne odpowiedzi serwera: najpierw na sprawdzenie, potem na ocenę.
function serverAnswers(...bodies: object[]) {
  const fetch = vi.fn<typeof globalThis.fetch>()
  for (const body of bodies) {
    fetch.mockResolvedValueOnce(new Response(JSON.stringify(body), { status: 200 }))
  }
  vi.stubGlobal('fetch', fetch)
  return fetch
}

function sentBody(fetch: ReturnType<typeof serverAnswers>, call: number) {
  return JSON.parse(fetch.mock.calls[call]![1]!.body as string)
}

function button(wrapper: ReturnType<typeof mount>, text: string) {
  return wrapper.findAll('button').find((found) => found.text().includes(text))!
}

// jsdom nie przewija strony.
Element.prototype.scrollIntoView = vi.fn<Element['scrollIntoView']>()

afterEach(() => vi.unstubAllGlobals())

// Tablica ma własne testy, a jsdom nie ma płótna ani ResizeObserver, więc tu jej nie ma.
const stubs = { TaskWhiteboard: true }

describe('PracticeTask', () => {
  it('checks the chosen answer and says it is right', async () => {
    const fetch = serverAnswers({ id: 3, points: 1, max_points: 1, answer: 'C' })
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task: TASK, mode: 'cwiczenie' },
    })

    expect(button(wrapper, 'Sprawdź').attributes('disabled')).toBeDefined()
    await button(wrapper, 'C.').trigger('click')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()

    expect(sentBody(fetch, 0)).toEqual({ mode: 'cwiczenie', answer: 'C' })
    expect(wrapper.find('[role="status"]').text()).toBe('Dobrze')
    expect(wrapper.findAll('.practice-task__rate').map((found) => found.text())).toEqual([
      'Łatwe',
      'Średnie',
      'Trudne',
      'Bardzo trudne',
    ])
  })

  it('marks a variant and sends its numbers with the answer', async () => {
    const fetch = serverAnswers({ id: 3, points: 1, max_points: 1, answer: 'C' })
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task: { ...TASK, variant: { a: 3, b: 2 } }, mode: 'powtorka' },
    })

    expect(wrapper.find('.practice-task__meta').text()).toMatch(/zad\. 5\s*·\s*wariant\s*·\s*1 pkt/)
    await button(wrapper, 'C.').trigger('click')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()

    expect(sentBody(fetch, 0)).toEqual({ mode: 'powtorka', answer: 'C', variant: { a: 3, b: 2 } })
  })

  it('shows no variant mark at the original', () => {
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task: TASK, mode: 'cwiczenie' },
    })

    expect(wrapper.find('.practice-task__meta').text()).not.toContain('wariant')
  })

  it('shows the key and leaves only the hard ratings after a wrong answer', async () => {
    serverAnswers({ id: 3, points: 0, max_points: 1, answer: 'C' })
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task: TASK, mode: 'losowe' },
    })

    await button(wrapper, 'A.').trigger('click')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()

    expect(wrapper.find('[role="status"]').text()).toBe('Źle. Poprawna odpowiedź: C')
    expect(button(wrapper, 'Łatwe').attributes('disabled')).toBeDefined()
    expect(button(wrapper, 'Średnie').attributes('disabled')).toBeDefined()
    expect(button(wrapper, 'Trudne').attributes('disabled')).toBeUndefined()
    expect(button(wrapper, 'C.').classes()).toContain('practice-task__choice--correct')
    expect(button(wrapper, 'C.').find('.practice-task__sign').text()).toBe('✓')
    expect(button(wrapper, 'A.').classes()).toContain('practice-task__choice--wrong')
    expect(button(wrapper, 'A.').find('.practice-task__sign').text()).toBe('✗')
    expect(button(wrapper, 'B.').find('.practice-task__sign').exists()).toBe(false)
  })

  it('sends the rating and asks for the next task', async () => {
    const fetch = serverAnswers(
      { id: 3, points: 1, max_points: 1, answer: 'C' },
      { due: '2026-10-27T12:00:00+00:00', after_exam: false },
    )
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task: TASK, mode: 'cwiczenie' },
    })

    await button(wrapper, 'C.').trigger('click')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()
    await button(wrapper, 'Trudne').trigger('click')
    await flushPromises()

    expect(fetch.mock.calls[1]![0]).toBe('/api/practice/solutions/3/rating')
    expect(sentBody(fetch, 1)).toEqual({ rating: 'trudny' })
    expect(wrapper.emitted('next')).toHaveLength(1)
  })

  it('shows the solution without an answer and rates the task very hard', async () => {
    const fetch = serverAnswers(
      { id: 3, points: 0, max_points: 1, answer: 'C' },
      { due: '2026-10-27T12:00:00+00:00', after_exam: false },
    )
    const wrapper = mount(PracticeTask, {
      global: { stubs: { ...stubs, AiSolution: true } },
      props: { task: TASK, mode: 'cwiczenie' },
    })

    await button(wrapper, 'Pokaż rozwiązanie').trigger('click')
    await flushPromises()

    expect(sentBody(fetch, 0)).toEqual({ mode: 'cwiczenie', gave_up: true })
    expect(sentBody(fetch, 1)).toEqual({ rating: 'bardzo-trudny' })
    expect(wrapper.text()).toContain('wraca w powtórkach jako bardzo trudne')
    expect(wrapper.find('ai-solution-stub').attributes('autostart')).toBe('true')
    expect(wrapper.emitted('next')).toBeUndefined()
    await button(wrapper, 'Dalej').trigger('click')
    expect(wrapper.emitted('next')).toHaveLength(1)
  })

  it('says when the task will not come back before the exam', async () => {
    serverAnswers(
      { id: 3, points: 1, max_points: 1, answer: 'C' },
      { due: '2027-06-01T12:00:00+00:00', after_exam: true },
    )
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task: TASK, mode: 'powtorka' },
    })

    await button(wrapper, 'C.').trigger('click')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()
    await button(wrapper, 'Łatwe').trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('nie wróci już przed egzaminem')
    expect(wrapper.emitted('next')).toBeUndefined()
    await button(wrapper, 'Dalej').trigger('click')
    expect(wrapper.emitted('next')).toHaveLength(1)
  })

  it('builds the true-false answer from every row', async () => {
    const fetch = serverAnswers({ id: 3, points: 1, max_points: 1, answer: 'PF' })
    const task: Task = {
      ...TASK,
      answer_format: 'prawda-falsz',
      choices: { '1': 'Zdanie pierwsze', '2': 'Zdanie drugie' },
    }
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task, mode: 'cwiczenie' },
    })

    await wrapper.find('[aria-label="Zdanie 1: prawda"]').trigger('click')
    expect(button(wrapper, 'Sprawdź').attributes('disabled')).toBeDefined()
    await wrapper.find('[aria-label="Zdanie 2: fałsz"]').trigger('click')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()

    expect(sentBody(fetch, 0).answer).toBe('PF')
  })

  it('pairs one letter with one digit when matching', async () => {
    const fetch = serverAnswers({ id: 3, points: 1, max_points: 1, answer: 'B1' })
    const task: Task = {
      ...TASK,
      answer_format: 'dobieranie',
      choices: { A: 'Tak', B: 'Nie', '1': 'bo $2>1$', '2': 'bo $2<1$' },
      connector: 'ponieważ',
    }
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task, mode: 'cwiczenie' },
    })

    await button(wrapper, 'A.').trigger('click')
    await button(wrapper, '2.').trigger('click')
    await button(wrapper, 'B.').trigger('click')
    await button(wrapper, '1.').trigger('click')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()

    expect(sentBody(fetch, 0).answer).toBe('B1')
  })

  it('takes one letter from A/B and one from C/D in two choices', async () => {
    const fetch = serverAnswers({ id: 3, points: 0, max_points: 1, answer: 'BD' })
    const task: Task = {
      ...TASK,
      answer_format: 'dwa-wybory',
      choices: { A: 'zielonych', B: 'niebieskich', C: '$7x-2$', D: '$7x+2$' },
    }
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task, mode: 'cwiczenie' },
    })

    await button(wrapper, 'D.').trigger('click')
    expect(button(wrapper, 'Sprawdź').attributes('disabled')).toBeDefined()
    await button(wrapper, 'A.').trigger('click')
    await button(wrapper, 'B.').trigger('click')
    await button(wrapper, 'C.').trigger('click')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()

    expect(sentBody(fetch, 0).answer).toBe('BC')
    expect(wrapper.find('.practice-task__choice--wrong').text()).toContain('C.')
    expect(wrapper.text()).toContain('B, D')
  })

  it('sends the final result of an open task once and shows the key when it is wrong', async () => {
    vi.useFakeTimers()
    const fetch = serverAnswers(
      { latex: '4' },
      { id: 3, points: 0, max_points: 2, answer: '$x = 3$' },
    )
    const task: Task = {
      ...TASK,
      answer_format: 'otwarte',
      choices: null,
      max_points: 2,
      results: [{ kind: 'liczba' }],
    }
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task, mode: 'cwiczenie' },
    })

    expect(button(wrapper, 'Wyślij odpowiedź').attributes('disabled')).toBeDefined()
    await flushPromises()
    const field = wrapper.find('math-field')
    ;(field.element as HTMLInputElement).value = '4'
    await field.trigger('input')
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    await button(wrapper, 'Wyślij odpowiedź').trigger('click')
    await flushPromises()
    vi.useRealTimers()

    expect(sentBody(fetch, 0)).toEqual({ kind: 'liczba', text: '4' })
    expect(sentBody(fetch, 1)).toEqual({ mode: 'cwiczenie', answers: ['4'] })
    expect(wrapper.find('.practice-task__result').text()).toContain('Źle 0/2 pkt. Poprawny wynik:')
    expect(wrapper.text()).toContain('Pokaż Konduktorowi rozwiązanie, a dostaniesz punkty')
    expect(wrapper.find('math-field').attributes('disabled')).toBeDefined()
    expect(button(wrapper, 'Łatwe').attributes('disabled')).toBeDefined()
  })

  it('sends an unchanged board for grading after a wrong result', async () => {
    serverAnswers({ latex: '4' }, { id: 3, points: 0, max_points: 2, answer: '$x = 3$' })
    const board = defineComponent({
      setup(_, { expose }) {
        expose({ version: () => 1, image: async () => new Blob(['kreski']) })
        return () => null
      },
    })
    const task: Task = {
      ...TASK,
      answer_format: 'otwarte',
      choices: null,
      max_points: 2,
      results: [{ kind: 'liczba' }],
    }
    const wrapper = mount(PracticeTask, {
      global: { stubs: { TaskWhiteboard: board } },
      props: { task, mode: 'cwiczenie' },
    })
    const boardFor = () => wrapper.findComponent(AiTutor).props('board')!()

    expect(await boardFor()).not.toBeNull()
    expect(await boardFor()).toBeNull()

    vi.useFakeTimers()
    await flushPromises()
    const field = wrapper.find('math-field')
    ;(field.element as HTMLInputElement).value = '4'
    await field.trigger('input')
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    await button(wrapper, 'Wyślij odpowiedź').trigger('click')
    await flushPromises()
    vi.useRealTimers()

    expect(await boardFor()).not.toBeNull()
    expect(await boardFor()).toBeNull()
  })

  it('sends a photo as the only and final answer', async () => {
    const fetch = serverAnswers({
      id: 3,
      points: 1,
      max_points: 2,
      answer: 'dowód',
      explanation: 'Brakuje wniosku.',
      reading: 'n(n+1)',
      request_id: 8,
      photo: true,
    })
    const task: Task = {
      ...TASK,
      answer_format: 'otwarte',
      choices: null,
      max_points: 2,
      results: [],
    }
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task, mode: 'cwiczenie' },
    })

    expect(button(wrapper, 'Wyślij odpowiedź').attributes('disabled')).toBeDefined()
    const photo = { picture: { image: 'aGVq', image_type: 'image/jpeg' }, preview: 'blob:1' }
    wrapper.getComponent(PhotoAnswer).vm.$emit('update:modelValue', photo)
    await flushPromises()
    await button(wrapper, 'Wyślij odpowiedź').trigger('click')
    await flushPromises()

    expect(fetch.mock.calls[0]![0]).toBe('/api/practice/tasks/7/grade')
    expect(sentBody(fetch, 0)).toEqual({
      mode: 'cwiczenie',
      photo_answer: true,
      ...photo.picture,
    })
    expect(wrapper.find('.practice-task__result').text()).toBe('Częściowo dobrze 1/2 pkt')
    expect(wrapper.text()).toContain('Brakuje wniosku.')
    // Odpowiedzi ze zdjęcia nie da się już poprawić w rozmowie.
    expect(wrapper.text()).not.toContain('Pokaż Konduktorowi rozwiązanie, a dostaniesz punkty')
    expect(wrapper.getComponent(AiTutor).props('grading')).toBeNull()
    expect(wrapper.getComponent(AiTutor).props('gradeChat')).toBeNull()
    expect(button(wrapper, 'Średnie').attributes('disabled')).toBeDefined()
    expect(button(wrapper, 'Trudne').attributes('disabled')).toBeUndefined()
  })

  it.each([
    [1, 3, false],
    [2, 4, false],
    [2, 3, true],
  ])('with %i of %i points lets the task be rated medium: %s', async (points, maxPoints, medium) => {
    serverAnswers({ id: 3, points, max_points: maxPoints, answer: 'C' })
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task: TASK, mode: 'cwiczenie' },
    })

    await button(wrapper, 'A.').trigger('click')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()

    expect(button(wrapper, 'Łatwe').attributes('disabled')).toBeDefined()
    expect(button(wrapper, 'Średnie').attributes('disabled') === undefined).toBe(medium)
  })

  it('lets the stronger model read a misread photo once more', async () => {
    const photoGrade = {
      id: 3,
      points: 1,
      max_points: 2,
      answer: 'dowód',
      explanation: 'Brakuje wniosku.',
      reading: 'nie za długo',
      request_id: 8,
      photo: true,
      can_reread: true,
    }
    const fetch = serverAnswers(photoGrade, {
      ...photoGrade,
      points: 2,
      explanation: 'Wniosek jest dobry.',
      can_reread: false,
    })
    const task: Task = { ...TASK, answer_format: 'otwarte', choices: null, max_points: 2, results: [] }
    const wrapper = mount(PracticeTask, { global: { stubs }, props: { task, mode: 'cwiczenie' } })
    wrapper.getComponent(PhotoAnswer).vm.$emit('update:modelValue', {
      picture: { image: 'aGVq', image_type: 'image/jpeg' },
      preview: 'blob:1',
    })
    await flushPromises()
    await button(wrapper, 'Wyślij odpowiedź').trigger('click')
    await flushPromises()

    await button(wrapper, 'Przeczytaj zdjęcie dokładniej').trigger('click')
    await flushPromises()

    expect(sentBody(fetch, 1)).toEqual({ mode: 'arkusz', solution_id: 3, strong: true })
    expect(wrapper.find('.practice-task__result').text()).toBe('Dobrze 2/2 pkt')
    expect(wrapper.text()).toContain('Wniosek jest dobry.')
    expect(wrapper.text()).not.toContain('Przeczytaj zdjęcie dokładniej')
  })

  it('shows the points without the key when the open result is right', async () => {
    vi.useFakeTimers()
    serverAnswers({ latex: '3' }, { id: 4, points: 2, max_points: 2, answer: '$x = 3$' })
    const task: Task = {
      ...TASK,
      answer_format: 'otwarte',
      choices: null,
      max_points: 2,
      results: [{ kind: 'liczba' }],
    }
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task, mode: 'cwiczenie' },
    })

    await flushPromises()
    const field = wrapper.find('math-field')
    ;(field.element as HTMLInputElement).value = '3'
    await field.trigger('input')
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    await button(wrapper, 'Wyślij odpowiedź').trigger('click')
    await flushPromises()
    vi.useRealTimers()

    expect(wrapper.find('.practice-task__result').text()).toBe('Dobrze 2/2 pkt')
    expect(wrapper.text()).not.toContain('Poprawny wynik')
  })

  it('shows the messages from the server', async () => {
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValue(
          new Response(JSON.stringify({ detail: ['Nie ma takiego zadania.'] }), { status: 404 }),
        ),
    )
    const wrapper = mount(PracticeTask, {
      global: { stubs },
      props: { task: TASK, mode: 'cwiczenie' },
    })

    await button(wrapper, 'C.').trigger('click')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()

    expect(wrapper.find('[role="alert"]').text()).toBe('Nie ma takiego zadania.')
  })
})
