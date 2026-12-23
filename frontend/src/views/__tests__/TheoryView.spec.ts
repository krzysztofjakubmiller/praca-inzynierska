import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import TheoryView from '../TheoryView.vue'
import { profile, type Profile } from '@/profile'
import type { Note } from '@/theory'

vi.mock('vue-router', () => ({ useRouter: () => ({}) }))
vi.mock('@/mathKeyboard', () => ({ loadMathLive: () => Promise.resolve() }))

const note: Note = {
  title: 'Postacie funkcji kwadratowej',
  lead: 'Trzy zapisy jednej funkcji.',
  position: 1,
  count: 5,
  next: null,
  sections: [],
  exercises: [],
  practice: [],
}

async function show(shown = note) {
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof globalThis.fetch>(async (url) => {
      const summary = { slug: 'postacie', title: note.title, open: false, exercises: 0, done: 0 }
      return new Response(JSON.stringify(String(url).endsWith('/postacie') ? shown : [summary]))
    }),
  )
  const wrapper = mount(TheoryView, {
    props: { exam: 'matura-podstawowa', topic: 'funkcja-kwadratowa', note: 'postacie' },
    global: { stubs: { RouterLink: RouterLinkStub, TaskWhiteboard: true, AnswerInput: true } },
  })
  await flushPromises()
  return wrapper
}

afterEach(() => {
  profile.value = null
  vi.unstubAllGlobals()
  document.documentElement.className = ''
})

it('strzałka u góry prowadzi do listy notatek', async () => {
  const back = (await show()).get('.theory__back')

  expect(back.attributes('href')).toBe('/matura-podstawowa/teoria')
  expect(back.text()).toBe('Notatki')
})

it('stawia rozwiązany przykład nad każdym ćwiczeniem', async () => {
  const exercise = (number: number) => ({
    key: `matura-podstawowa/funkcja-kwadratowa/postacie/${number}`,
    title: 'Suma kolejnych liczb',
    example: { task: `Treść przykładu ${number}`, steps: ['Dodajemy.'], answer: '3' },
    content: `Treść ćwiczenia ${number}`,
    kind: 'liczba' as const,
    steps: ['Dodajemy.'],
    trap: false,
    figure: null,
    answer: null,
  })
  const wrapper = await show({ ...note, exercises: [exercise(1), exercise(2)] })
  const text = wrapper.get('#zadania').text()
  const places = ['Przykład 1', 'Ćwiczenie 1', 'Przykład 2', 'Ćwiczenie 2'].map((name) =>
    text.indexOf(name),
  )

  expect(places).not.toContain(-1)
  expect(places).toEqual([...places].sort((a, b) => a - b))
})

it('drukuje notatkę w kolorze albo czarno-biało', async () => {
  const print = vi.fn<() => void>()
  vi.stubGlobal('print', print)
  const wrapper = await show()
  const gray = () => document.documentElement.classList.contains('print-grayscale')
  const [color, blackAndWhite] = wrapper.findAll('.print__button')

  expect(color!.text()).toBe('Drukuj notatkę w kolorze')
  await color!.trigger('click')
  expect(gray()).toBe(false)

  expect(blackAndWhite!.text()).toBe('Drukuj notatkę czarno-biało')
  await blackAndWhite!.trigger('click')
  expect(gray()).toBe(true)
  expect(print).toHaveBeenCalledTimes(2)
})

it('tylko korepetytor może zadać notatkę jako pracę domową', async () => {
  profile.value = { is_tutor: false } as Profile
  expect((await show()).text()).not.toContain('Zadaj jako pracę domową')

  profile.value = { is_tutor: true } as Profile
  expect((await show()).text()).toContain('Zadaj jako pracę domową')
})
