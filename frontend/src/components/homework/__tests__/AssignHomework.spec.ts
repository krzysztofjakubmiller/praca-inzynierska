import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import AssignHomework from '../AssignHomework.vue'
import { fieldValue, nextLesson } from '@/homework'
import { topicTasks, type TopicTask } from '@/practice'
import { tutorApi } from '@/tutor'

vi.mock('@/practice', async (original) => ({
  ...(await original<typeof import('@/practice')>()),
  topicTasks: vi.fn<typeof topicTasks>(),
}))

const LESSON = { weekday: 1, time: '17:30' }

const task: TopicTask = {
  id: 11,
  source: 'Maj',
  year: 2025,
  formula: 2023,
  number: 4,
  subnumber: null,
  number_in_topic: 1,
  max_points: 1,
  points: null,
  due: null,
  filters: [],
}

beforeEach(() => {
  vi.restoreAllMocks()
  vi.spyOn(tutorApi, 'homework').mockResolvedValue([])
  vi.spyOn(tutorApi, 'assign').mockResolvedValue([])
  vi.spyOn(tutorApi, 'saveLesson').mockResolvedValue(undefined)
  vi.mocked(topicTasks).mockResolvedValue({
    topic: { code: 'logarytmy', name: 'Logarytmy', number: 3 },
    filters: [],
    tasks: [task, { ...task, id: 12, number: 5, number_in_topic: 2 }],
  })
})

async function open(lesson: typeof LESSON | null) {
  const student = {
    id: 3,
    label: 'ola@example.com',
    nickname: null,
    exams: ['matura-podstawowa'],
    lesson,
    studied_topics: {},
    topics: {},
  }
  const view = mount(AssignHomework, {
    props: { student },
    global: { stubs: { RouterLink: { template: '<a><slot /></a>' } } },
  })
  await flushPromises()
  return view
}

it('zadaje wybrane zadania na najbliższe zajęcia', async () => {
  const view = await open(LESSON)
  const form = view.find('.assign__form')
  await form.findAll('select')[0]!.setValue('zadania')
  await flushPromises()
  await form.findAll('select')[1]!.setValue('logarytmy')
  await flushPromises()
  expect(form.find('button[type="submit"]').attributes('disabled')).toBeDefined()

  await form.findAll('input[type="checkbox"]')[1]!.setValue(true)
  await form.find('textarea').setValue('Bez kalkulatora')
  await form.trigger('submit')
  await flushPromises()

  expect(tutorApi.assign).toHaveBeenCalledWith(3, {
    exam: 'matura-podstawowa',
    kind: 'zadania',
    item_key: 'logarytmy',
    task_count: null,
    task_ids: [12],
    message: 'Bez kalkulatora',
    due_at: nextLesson(LESSON, new Date()).toISOString(),
  })
})

it('przyciskiem przesuwa termin o tydzień albo go usuwa', async () => {
  const view = await open(LESSON)
  const field = view.find<HTMLInputElement>('input[type="datetime-local"]').element
  const buttons = view.findAll('.assign__due')
  const pressed = () => buttons.map((button) => button.attributes('aria-pressed'))
  expect(pressed()).toEqual(['true', 'false', 'false'])

  await buttons[1]!.trigger('click')
  expect(field.value).toBe(fieldValue(nextLesson(LESSON, new Date(), 1)))
  expect(pressed()).toEqual(['false', 'true', 'false'])

  await buttons[2]!.trigger('click')
  expect(field.value).toBe('')
})

it('nie proponuje więcej zadań, niż jest w temacie', async () => {
  const view = await open(null)
  const form = view.find('.assign__form')
  await form.findAll('select')[1]!.setValue('logarytmy')
  await flushPromises()
  await form.trigger('submit')
  await flushPromises()

  expect(tutorApi.assign).toHaveBeenCalledWith(
    3,
    expect.objectContaining({ kind: 'temat', task_count: 2, due_at: null }),
  )
})

it('po zapisaniu terminu zajęć wpisuje go w termin pracy', async () => {
  const view = await open(null)
  await view.find('.assign__lesson select').setValue(LESSON.weekday)
  await view.find('.assign__lesson input').setValue(LESSON.time)
  await view.find('.assign__lesson').trigger('submit')
  await flushPromises()

  expect(tutorApi.saveLesson).toHaveBeenCalledWith(3, LESSON)
  const field = view.find<HTMLInputElement>('input[type="datetime-local"]').element
  expect(field.value).toBe(fieldValue(nextLesson(LESSON, new Date())))
})
