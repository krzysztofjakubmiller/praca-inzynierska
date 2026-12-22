import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'

import { savedDiagnostic } from '@/diagnostic'
import { profile } from '@/profile'
import router from '@/router'
import DiagnosticView from '@/views/DiagnosticView.vue'

const EXAM = 'matura-podstawowa'
const TOPICS = ['statystyka', 'potegi', 'ciagi']
const TASKS = TOPICS.map((topic, index) => ({
  id: index + 1,
  exam: EXAM,
  topic,
  content: `Treść ${topic}`,
  answer_format: 'wielokrotny-wybor',
  choices: { A: '1', B: '2', C: '3', D: '4' },
  connector: null,
  figures: null,
  max_points: 1,
}))
const KEY = 'B'
const sent: string[][] = []

beforeEach(async () => {
  localStorage.clear()
  sent.length = 0
  profile.value = null
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof fetch>(async (url, init) => {
      if (!String(url).includes('/api/diagnostic/')) return new Response('{}', { status: 401 })
      if (!init?.body) return Response.json(TASKS)
      const { answers } = JSON.parse(String(init.body)) as { answers: string[] }
      sent.push(answers)
      return Response.json(
        answers.map((given, index) => ({
          topic: TOPICS[index],
          result: given === KEY ? 'dobrze' : given ? 'zle' : 'nie-wiem',
          answer: KEY,
          exam_points: 4,
        })),
      )
    }),
  )
  await router.push(`/${EXAM}/arkusz-diagnostyczny`)
})

afterEach(() => vi.unstubAllGlobals())

async function render() {
  const page = mount(DiagnosticView, {
    props: { exam: EXAM },
    global: { plugins: [router], stubs: { TaskWhiteboard: true } },
  })
  await flushPromises()
  const click = async (label: string) => {
    await page
      .findAll('button')
      .find((item) => item.text().startsWith(label))!
      .trigger('click')
    await flushPromises()
  }
  return { page, click }
}

it('leads a guest from the first task to the summary', async () => {
  const { page, click } = await render()
  expect(page.text()).toContain('Zadanie 1 z 3')
  await click('B.')
  await click('Dalej')
  await click('A.')
  await click('Dalej')
  await click('Nie wiem')

  expect(sent).toEqual([['B', 'A', '']])
  expect(page.find('[aria-label="Wynik: 1 z 3"]').exists()).toBe(true)
  expect(page.text()).toContain('+8 pkt')
  expect(page.find('.route__stop--start').text()).toContain('Potęgi')
  expect(page.findAll('.route__stop--nie-wiem')).toHaveLength(1)
  expect(page.text()).toContain('Załóż konto')
  expect(savedDiagnostic(EXAM).finished).toBe(true)
})

it('goes back to the previous task with its answer', async () => {
  const { page, click } = await render()
  await click('B.')
  await click('Dalej')
  await click('Wstecz')
  expect(page.text()).toContain('Zadanie 1 z 3')
  expect(page.find('button[aria-pressed="true"]').text()).toMatch(/^B\./)
})

it('comes back after a refresh to the same task', async () => {
  const first = await render()
  await first.click('Nie wiem')
  first.page.unmount()
  const { page } = await render()
  expect(page.text()).toContain('Zadanie 2 z 3')
})
