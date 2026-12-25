import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import AssignHomework from '../AssignHomework.vue'
import { fieldValue, nextLesson, type Homework } from '@/homework'
import { topicTasks, type TopicTask } from '@/practice'
import { tutorApi } from '@/tutor'

vi.mock('@/practice', async (original) => ({
  ...(await original<typeof import('@/practice')>()),
  topicTasks: vi.fn<typeof topicTasks>(),
}))

const TUESDAY = 1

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

// jsdom nie przewija strony.
Element.prototype.scrollIntoView = () => {}

beforeEach(() => {
  vi.restoreAllMocks()
  vi.spyOn(tutorApi, 'homework').mockResolvedValue([])
  vi.spyOn(tutorApi, 'assign').mockResolvedValue([])
  vi.spyOn(tutorApi, 'changeHomework').mockResolvedValue([])
  vi.spyOn(tutorApi, 'saveLesson').mockResolvedValue(undefined)
  vi.mocked(topicTasks).mockResolvedValue({
    topic: { code: 'logarytmy', name: 'Logarytmy', number: 3 },
    filters: [],
    tasks: [task, { ...task, id: 12, number: 5, number_in_topic: 2 }],
  })
})

async function open(lesson_weekday: number | null) {
  const student = {
    id: 3,
    label: 'ola@example.com',
    nickname: null,
    exams: ['matura-podstawowa'],
    lesson_weekday,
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
  const view = await open(TUESDAY)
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
    due_at: fieldValue(nextLesson(TUESDAY, new Date())),
  })
})

it('przyciskiem przesuwa termin o tydzień albo go usuwa', async () => {
  const view = await open(TUESDAY)
  const field = view.find<HTMLInputElement>('input[type="date"]').element
  const buttons = view.findAll('.assign__due')
  const pressed = () => buttons.map((button) => button.attributes('aria-pressed'))
  expect(pressed()).toEqual(['true', 'false', 'false'])

  await buttons[1]!.trigger('click')
  expect(field.value).toBe(fieldValue(nextLesson(TUESDAY, new Date(), 1)))
  expect(pressed()).toEqual(['false', 'true', 'false'])

  await buttons[2]!.trigger('click')
  expect(field.value).toBe('')
})

it('po zadaniu zostawia termin i rodzaj, a czyści tylko wybraną rzecz', async () => {
  const view = await open(TUESDAY)
  const form = view.find('.assign__form')
  const [what, item] = form.findAll('select')
  await what!.setValue('caly-temat')
  await item!.setValue('logarytmy')
  await view.findAll('.assign__due')[1]!.trigger('click')
  await form.trigger('submit')
  await flushPromises()

  expect(what!.element.value).toBe('caly-temat')
  expect(item!.element.value).toBe('')
  const field = view.find<HTMLInputElement>('input[type="date"]').element
  expect(field.value).toBe(fieldValue(nextLesson(TUESDAY, new Date(), 1)))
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

it('zadaje cały temat bez pytania o liczbę zadań', async () => {
  const view = await open(null)
  const form = view.find('.assign__form')
  await form.findAll('select')[1]!.setValue('logarytmy')
  await form.findAll('select')[0]!.setValue('caly-temat')
  await flushPromises()
  expect(form.find('input[type="number"]').exists()).toBe(false)
  expect(form.text()).toContain('Zadań w temacie: 2.')

  await form.trigger('submit')
  await flushPromises()

  expect(tutorApi.assign).toHaveBeenCalledWith(
    3,
    expect.objectContaining({ kind: 'temat', item_key: 'logarytmy', task_count: null }),
  )
})

it('po zapisaniu dnia zajęć wpisuje go w termin pracy', async () => {
  const view = await open(null)
  await view.find('.assign__lesson select').setValue(TUESDAY)
  await view.find('.assign__lesson').trigger('submit')
  await flushPromises()

  expect(tutorApi.saveLesson).toHaveBeenCalledWith(3, TUESDAY)
  const field = view.find<HTMLInputElement>('input[type="date"]').element
  expect(field.value).toBe(fieldValue(nextLesson(TUESDAY, new Date())))
})

describe('zmiana zadanej pracy', () => {
  const work: Homework = {
    id: 8,
    exam: 'matura-podstawowa',
    kind: 'zadania',
    item_key: 'logarytmy',
    whole_topic: false,
    message: 'Bez kalkulatora',
    due_at: '2027-01-11',
    created_at: '2026-12-20T12:00:00Z',
    available: true,
    title: 'Logarytmy',
    sheet: null,
    tasks: [{ id: 12, number: '3.2', done: false, correct: false }],
    done: 0,
    correct: 0,
    total: 1,
    finished: false,
    result: null,
  }

  async function edit(changes: Partial<Homework> = {}) {
    vi.mocked(tutorApi.homework).mockResolvedValue([{ ...work, ...changes }])
    const view = await open(TUESDAY)
    await view.find('.homework__actions button').trigger('click')
    await flushPromises()
    return view
  }

  it('wypełnia formularz i zapisuje nowy termin tej samej pracy', async () => {
    const view = await edit()
    const field = view.find<HTMLInputElement>('input[type="date"]')
    expect(field.element.value).toBe('2027-01-11')
    await field.setValue('2027-01-18')
    await view.find('.assign__form').trigger('submit')
    await flushPromises()

    expect(tutorApi.assign).not.toHaveBeenCalled()
    expect(tutorApi.changeHomework).toHaveBeenCalledWith(3, 8, {
      exam: 'matura-podstawowa',
      kind: 'zadania',
      item_key: 'logarytmy',
      task_count: null,
      task_ids: [12],
      message: 'Bez kalkulatora',
      due_at: '2027-01-18',
    })
    expect(view.find('.assign__actions').text()).toBe('Zadaj')
    expect(field.element.value).toBe(fieldValue(nextLesson(TUESDAY, new Date())))
  })

  it('pokazuje zadaną liczbę zadań, a anulowanie wraca do zadawania', async () => {
    const view = await edit({ kind: 'temat', tasks: [], total: 1 })
    expect(view.find<HTMLInputElement>('input[type="number"]').element.value).toBe('1')

    await view.findAll('.assign__actions button')[1]!.trigger('click')

    expect(view.find('.assign__actions').text()).toBe('Zadaj')
    expect(view.find('textarea').element.value).toBe('')
  })

  it('sama pokazuje nowy postęp ucznia', async () => {
    vi.useFakeTimers()
    vi.mocked(tutorApi.homework).mockResolvedValue([
      { ...work, kind: 'temat', tasks: [], total: 5 },
    ])
    const view = await open(TUESDAY)
    expect(view.text()).toContain('0 z 5 zadań')

    vi.mocked(tutorApi.homework).mockResolvedValue([
      { ...work, kind: 'temat', tasks: [], total: 5, done: 2, correct: 1 },
    ])
    await vi.advanceTimersByTimeAsync(30_000)

    expect(view.text()).toContain('2 z 5 zadań, 1 dobrze')
    view.unmount()
    vi.useRealTimers()
  })
})

it('po nieudanym pobraniu nie twierdzi, że nic nie zadano', async () => {
  vi.mocked(tutorApi.homework).mockRejectedValue(new Error('Serwer nie odpowiada.'))
  const view = await open(TUESDAY)

  expect(view.find('[role="alert"]').text()).toBe('Serwer nie odpowiada.')
  expect(view.text()).not.toContain('Nic jeszcze nie zadano.')
})
