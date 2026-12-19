import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import SheetView from '../SheetView.vue'
import AiTutor from '@/components/task/AiTutor.vue'
import { emptyGiven, loadProgress, saveProgress, startProgress, type Sheet } from '@/sheets'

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
  check: null,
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
    ],
  })
  const view = mount(SheetView, {
    props: { exam: EXAM, sheetKey: key },
    global: { plugins: [router], stubs: { AiTutor: true, AiSolution: true, MathText: true } },
  })
  await flushPromises()
  const button = (name: string) => view.findAll('button').find((item) => item.text() === name)
  return { view, button }
}

beforeEach(() => {
  localStorage.clear()
  sent = []
  vi.stubGlobal('scrollTo', vi.fn<typeof window.scrollTo>())
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof fetch>(async (url, options) => {
      if (!options?.body) return answer(sheet)
      const body = JSON.parse(options.body as string)
      sent.push({ url: String(url), body })
      const open = body.answer.task_id === 2
      return answer({
        attempt_id: 9,
        id: open ? 22 : 21,
        points: 0,
        max_points: open ? 2 : 1,
        answer: open ? 'dowód' : 'B',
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

it('dowód idzie do oceny konduktora, a jego punkty zostają przy zadaniu', async () => {
  const progress = startProgress(sheet.tasks, Date.now())
  progress.current = 1
  progress.attemptId = 9
  saveProgress(EXAM, KEY, progress)
  const { view, button } = await open()
  const tutor = view.getComponent(AiTutor)

  await button('Oddaj dowód konduktorowi')!.trigger('click')
  await flushPromises()
  expect(sent[0]!.body).toMatchObject({ attempt_id: 9, answer: { task_id: 2 } })
  expect(tutor.props('grading')).toMatchObject({ solutionId: 22, mode: 'arkusz' })
  expect(view.text()).not.toContain('0 z 2 pkt')
  const number = () => view.findAll('.sheet__number')[1]!.attributes('title')
  expect(number()).toBeUndefined()

  tutor.vm.$emit('graded', {
    id: 22,
    points: 1,
    max_points: 2,
    answer: 'dowód',
    explanation: 'Brakuje wniosku.',
    reading: 'n(n+1)',
    request_id: 5,
  })
  await flushPromises()
  expect(view.text()).toContain('1 z 2 pkt')
  expect(number()).toBe('częściowo dobrze')
  expect(loadProgress(EXAM, KEY)!.given[2]!.checked!.points).toBe(1)
})

it('arkusz CKE sprawdza odpowiedzi dopiero po oddaniu', async () => {
  saveProgress(EXAM, 'maj-2026-5-2023', {
    ...startProgress(sheet.tasks, Date.now()),
    given: { 1: emptyGiven(sheet.tasks[0]!), 2: emptyGiven(sheet.tasks[1]!) },
  })
  const { view, button } = await open('maj-2026-5-2023')

  expect(button('Następne')).toBeDefined()
  expect(view.find('.sheet__stats').exists()).toBe(false)
  expect(button('Sprawdź odpowiedź')).toBeUndefined()
  expect(view.findComponent(AiTutor).exists()).toBe(false)
})

it('pokazuje, ile zadań jest z tematów już przerabianych, a ile z nowych', async () => {
  sheet.tasks[0]!.studied = true
  const { view, button } = await open()
  sheet.tasks[0]!.studied = false

  expect(view.text()).toContain('★ 1 zadanie z tematów już przerabianych, 1 z nowych.')
  await button('Zacznij arkusz')!.trigger('click')
  expect(view.findAll('.sheet__number--studied').map((item) => item.text())).toEqual(['1'])
})
