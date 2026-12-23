import { flushPromises, mount } from '@vue/test-utils'
import { beforeAll, expect, it, vi } from 'vitest'
import HomeworkView from '../HomeworkView.vue'
import { fieldValue, loadHomework, markHomeworkSeen, type Homework } from '@/homework'
import { profile, type Profile } from '@/profile'
import router from '@/router'

vi.mock('@/homework', async (original) => ({
  ...(await original<typeof import('@/homework')>()),
  loadHomework: vi.fn<typeof loadHomework>(),
  markHomeworkSeen: vi.fn<typeof markHomeworkSeen>(),
}))

beforeAll(() => {
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
})

const DAY = 24 * 60 * 60 * 1000

function work(changes: Partial<Homework>): Homework {
  return {
    id: 1,
    exam: 'matura-podstawowa',
    kind: 'notatka',
    item_key: 'logarytmy/wzory',
    whole_topic: false,
    message: null,
    due_at: null,
    created_at: '2026-12-22T10:00:00Z',
    available: true,
    title: 'Wzory',
    sheet: null,
    tasks: [],
    done: 0,
    correct: null,
    total: 4,
    finished: false,
    result: null,
    ...changes,
  }
}

async function open(works: Homework[]) {
  vi.mocked(loadHomework).mockResolvedValue(works)
  const view = mount(HomeworkView, {
    props: { exam: 'matura-podstawowa' },
    global: { plugins: [router] },
  })
  await flushPromises()
  return view
}

it('gasi kropkę dopiero po wczytaniu listy', async () => {
  profile.value = { new_homework: true } as Profile
  vi.mocked(loadHomework).mockRejectedValueOnce(new Error('brak sieci'))
  mount(HomeworkView, { props: { exam: 'matura-podstawowa' }, global: { plugins: [router] } })
  await flushPromises()
  expect(markHomeworkSeen).not.toHaveBeenCalled()
  expect(profile.value.new_homework).toBe(true)

  await open([work({})])
  expect(markHomeworkSeen).toHaveBeenCalledOnce()
  expect(profile.value.new_homework).toBe(false)
  profile.value = null
})

it('pokazuje najpierw zaległe, potem do zrobienia i zrobione', async () => {
  const view = await open([
    work({ id: 1, title: 'Stara', due_at: fieldValue(new Date(Date.now() - 2 * DAY)) }),
    work({ id: 2, title: 'Nowa', due_at: fieldValue(new Date(Date.now() + 2 * DAY)) }),
    work({ id: 3, title: 'Gotowa', done: 4, finished: true }),
  ])

  expect(view.findAll('h2').map((title) => title.text())).toEqual([
    'Zaległe (1)',
    'Do zrobienia (1)',
    'Zrobione (1)',
  ])
  expect(view.find('.homework--overdue').text()).toContain('Po terminie: 2 dni')
  expect(view.text()).toContain('Zostało: 2 dni')
  expect(view.find('.homework a.button').attributes('href')).toBe(
    '/matura-podstawowa/teoria/logarytmy/wzory',
  )
})

it('prowadzi do każdego z wybranych zadań', async () => {
  const tasks = [
    { id: 5, number: '3.1', done: true, correct: false },
    { id: 8, number: '3.4', done: false, correct: false },
  ]
  const view = await open([
    work({
      kind: 'zadania',
      item_key: 'logarytmy',
      title: 'Logarytmy',
      tasks,
      done: 1,
      correct: 0,
    }),
  ])

  const links = view.findAll('a.homework__task')
  expect(links.map((link) => link.attributes('href'))).toEqual([
    '/matura-podstawowa/cwicz/logarytmy/5',
    '/matura-podstawowa/cwicz/logarytmy/8',
  ])
  expect(links[0]!.attributes('aria-label')).toBe('Zadanie 3.1, źle')
})

it('mówi, że nic nie jest zadane', async () => {
  expect((await open([])).text()).toContain('Nie masz teraz nic zadanego.')
})
