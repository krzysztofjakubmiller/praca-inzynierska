import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import SheetResultView from '../SheetResultView.vue'

vi.mock('vue-router', () => ({ useRouter: () => ({ push: () => {} }) }))

const TASK = {
  solution_id: 21,
  task_id: 7,
  topic: 'czas-i-predkosc',
  topic_name: 'Czas i prędkość',
  studied: false,
  number: 16,
  subnumber: null,
  answer_format: 'otwarte',
  content: 'Uzasadnij, że przejazd trwał dłużej niż godzinę.',
  choices: null,
  connector: null,
  figures: null,
  max_points: 3,
  points: 2,
  tutor_graded: true,
  photo: true,
  chat: false,
  told: false,
  can_reread: true,
  student_points: null,
  admin_points: null,
  answer: null,
  answers: [],
  key: '$62{,}5$ min',
  variant: null,
  seconds: 60,
  solved_at: null,
  plan_seconds: 600,
  average_seconds: null,
  rating: null,
  in_reviews: false,
}
const RESULT = {
  id: 34,
  exam: 'e8',
  key: 'maj-2026-5-2023',
  source: 'Maj',
  year: 2026,
  month: 5,
  formula: 2023,
  minutes: 125,
  finished_at: '2026-12-22T18:00:00Z',
  used_seconds: 60,
  points: 2,
  max_points: 3,
  tasks: [TASK],
}

const AiTutorStub = defineComponent({
  emits: ['graded'],
  setup(_, { expose }) {
    expose({ open: () => {} })
    return () => null
  },
})

afterEach(() => vi.unstubAllGlobals())

it('źle odczytane zdjęcie można przeczytać dokładniej także po oddaniu arkusza', async () => {
  const graded = { id: 21, points: 3, max_points: 3, answer: '', explanation: 'Wniosek jest dobry.' }
  const fetch = vi
    .fn<typeof globalThis.fetch>()
    .mockResolvedValueOnce(new Response(JSON.stringify(RESULT)))
    .mockResolvedValueOnce(new Response(JSON.stringify(graded)))
    .mockResolvedValueOnce(new Response(JSON.stringify(RESULT)))
  vi.stubGlobal('fetch', fetch)
  const view = mount(SheetResultView, {
    props: { exam: 'e8', id: '34' },
    global: { stubs: { RouterLink: true } },
  })
  await flushPromises()

  const button = () => view.findAll('button').find((item) => item.text().includes('dokładniej'))
  await button()!.trigger('click')
  await flushPromises()

  expect(JSON.parse(fetch.mock.calls[1]![1]!.body as string)).toEqual({
    mode: 'arkusz',
    solution_id: 21,
    strong: true,
  })
  expect(view.text()).toContain('3/3 pkt')
  expect(view.text()).toContain('Wniosek jest dobry.')
  expect(button()).toBeUndefined()
})

it('po ocenie Konduktora raport nie mówi już, że oceniał program', async () => {
  const task = { ...TASK, points: 0, tutor_graded: false, photo: false, can_reread: false }
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(JSON.stringify({ ...RESULT, points: 0, tasks: [task] }))),
  )
  const view = mount(SheetResultView, {
    props: { exam: 'e8', id: '34' },
    global: { stubs: { RouterLink: true, AiTutor: AiTutorStub } },
  })
  await flushPromises()
  expect(view.text()).toContain('Konduktor nie oceniał')

  await view
    .findAll('button')
    .find((item) => item.text() === 'Wyślij rozwiązanie Konduktorowi')!
    .trigger('click')
  await flushPromises()
  view.findComponent(AiTutorStub).vm.$emit('graded', { points: 3, max_points: 3 })
  await flushPromises()

  expect(view.text()).toContain('Konduktor: 3 pkt')
})

it('mówi, ile zadań samo wróci w powtórkach, a uczeń może ocenić trudność inaczej', async () => {
  const tasks = [
    { ...TASK, task_id: 7, points: 0, in_reviews: true },
    { ...TASK, task_id: 8, points: 3 },
    { ...TASK, task_id: 9, points: 0, solution_id: null, photo: false, can_reread: false, in_reviews: true },
  ]
  const fetch = vi
    .fn<typeof globalThis.fetch>()
    .mockResolvedValueOnce(new Response(JSON.stringify({ ...RESULT, tasks })))
    .mockResolvedValueOnce(
      new Response(JSON.stringify({ due: '2026-12-26T09:00:00Z', after_exam: false })),
    )
  vi.stubGlobal('fetch', fetch)
  const view = mount(SheetResultView, {
    props: { exam: 'e8', id: '34' },
    global: { stubs: { RouterLink: true, AiTutor: AiTutorStub } },
  })
  await flushPromises()
  const sentence = () => view.get('.result__reviews').text().replace(/\s+/g, ' ')
  expect(sentence()).toBe('2 zadania bez pełnych punktów wrócą w powtórkach.')
  expect(view.text()).toContain('Wróci w powtórkach jako trudne.')
  expect(view.text()).toContain('jako nierobione i wróci w powtórkach.')

  const hardest = view.findAll('.result__rate').find((item) => item.text() === 'Bardzo trudne')!
  await hardest.trigger('click')
  await flushPromises()
  expect(fetch.mock.calls[1]![0]).toContain('/solutions/21/rating')
  expect(view.text()).not.toContain('Wróci w powtórkach jako trudne.')
  expect(sentence()).toContain('2 zadania')
})
