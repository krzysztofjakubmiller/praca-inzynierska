import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import TheoryExercise from '../TheoryExercise.vue'
import { profile, type Profile } from '@/profile'
import type { Exercise } from '@/theory'

const EXERCISE: Exercise = {
  key: 'matura-podstawowa/funkcja-kwadratowa/nierownosci-kwadratowe/1',
  title: 'Część pod osią',
  content: 'Rozwiąż nierówność $x^2-10x+21 < 0$.',
  kind: 'przedzial',
  steps: ['Krok pierwszy.', 'Krok drugi.'],
  trap: false,
  figure: null,
  example: { task: 'Oblicz $1+2$.', steps: ['Dodajemy.'], answer: '3' },
  answer: null,
}

// Pole wyniku z edytorem wzorów zastępuje zwykłe pole, które od razu uznaje wpis za czytelny.
const AnswerInput = {
  props: ['modelValue', 'readable', 'kind', 'label', 'correct'],
  emits: ['update:modelValue', 'update:readable'],
  template: `<input @input="$emit('update:modelValue', $event.target.value); $emit('update:readable', true)" />`,
}

function serverAnswers(...bodies: object[]) {
  const fetch = vi.fn<typeof globalThis.fetch>()
  for (const body of bodies) fetch.mockResolvedValueOnce(new Response(JSON.stringify(body)))
  vi.stubGlobal('fetch', fetch)
  return fetch
}

function mountExercise() {
  return mount(TheoryExercise, {
    props: { exercise: EXERCISE, number: 1, about: 'Nierówności kwadratowe' },
    global: { stubs: { AnswerInput, TaskWhiteboard: true, AiTutor: true } },
  })
}

function button(wrapper: ReturnType<typeof mountExercise>, text: string) {
  return wrapper.findAll('button').find((item) => item.text().includes(text))!
}

beforeEach(() => {
  profile.value = { exams: ['matura-podstawowa'] } as Profile
})
afterEach(() => vi.unstubAllGlobals())

describe('TheoryExercise', () => {
  it('lets a guest check the answer but hides the tutor', () => {
    profile.value = null
    const wrapper = mountExercise()

    expect(button(wrapper, 'Sprawdź')).toBeDefined()
    expect(button(wrapper, 'Zapytaj Konduktora')).toBeUndefined()
    expect(wrapper.text()).not.toContain('zdjęcie')
  })

  it('lets the student try again after a wrong answer and marks it done when right', async () => {
    const fetch = serverAnswers(
      { correct: false, answer: null },
      { correct: true, answer: '$x \\in (3; 7)$' },
    )
    const wrapper = mountExercise()

    await wrapper.find('input').setValue('(3; 8)')
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('Jeszcze nie')
    expect(wrapper.findComponent(AnswerInput).props('correct')).toBe(false)

    await wrapper.find('input').setValue('(3; 7)')
    expect(wrapper.text()).not.toContain('Jeszcze nie')
    expect(wrapper.findComponent(AnswerInput).props('correct')).toBeNull()
    await button(wrapper, 'Sprawdź').trigger('click')
    await flushPromises()

    expect(fetch.mock.calls[1]![0]).toBe(`/api/theory/exercises/${EXERCISE.key}/check`)
    expect(wrapper.text()).toContain('zrobione')
    expect(wrapper.emitted('done')).toHaveLength(1)
  })

  it('shows the solution one step at a time', async () => {
    const wrapper = mountExercise()

    await button(wrapper, 'Pokaż krok po kroku').trigger('click')
    expect(wrapper.findAll('.theory-exercise__steps li')).toHaveLength(1)

    await button(wrapper, 'Następny krok').trigger('click')
    expect(wrapper.text()).toContain('Krok drugi.')
    expect(button(wrapper, 'Następny krok')).toBeUndefined()
  })
})
