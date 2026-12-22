import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import TutorSheetsView from '../TutorSheetsView.vue'
import { topicTasks, type TopicTask } from '@/practice'
import { tutorApi, type TutorSheet } from '@/tutor'

vi.mock('@/practice', async (original) => ({
  ...(await original<typeof import('@/practice')>()),
  topicTasks: vi.fn<typeof topicTasks>(),
}))

const saved: TutorSheet = {
  id: 5,
  key: 'zestaw-5-dom',
  exam: 'matura-podstawowa',
  title: 'Powtórka',
  tasks: 2,
  points: 3,
  minutes: 11,
}

function task(id: number, points: number): TopicTask {
  return {
    id,
    source: 'Maj',
    year: 2025,
    formula: 2023,
    number: id,
    subnumber: null,
    number_in_topic: 1,
    max_points: points,
    points: null,
    due: null,
    filters: [],
  }
}

beforeEach(() => {
  vi.restoreAllMocks()
  vi.spyOn(tutorApi, 'ownSheets').mockResolvedValue([])
  vi.spyOn(tutorApi, 'addSheet').mockResolvedValue([saved])
  vi.mocked(topicTasks).mockImplementation(async (_exam, code) => ({
    topic: { code, name: code, number: code === 'logarytmy' ? 3 : 4 },
    filters: [],
    tasks: [code === 'logarytmy' ? task(11, 1) : task(21, 2)],
  }))
})

async function open() {
  const view = mount(TutorSheetsView, {
    global: { stubs: { RouterLink: { template: '<a><slot /></a>' } } },
  })
  await view.findAll('select')[0]!.setValue('matura-podstawowa')
  await flushPromises()
  return view
}

async function pick(view: Awaited<ReturnType<typeof open>>, topic: string) {
  await view.findAll('select')[1]!.setValue(topic)
  await flushPromises()
  await view.find('input[type="checkbox"]').setValue(true)
}

it('układa arkusz z zadań z dwóch tematów', async () => {
  const view = await open()
  expect(view.find('button[type="submit"]').attributes('disabled')).toBeDefined()
  await pick(view, 'logarytmy')
  await pick(view, 'funkcja-kwadratowa')
  expect(view.find('h3').text()).toBe('W arkuszu: 2 zadania, 3 pkt')

  await view.find('input[maxlength]').setValue('Powtórka')
  await view.find('form').trigger('submit')
  await flushPromises()

  expect(tutorApi.addSheet).toHaveBeenCalledWith({
    exam: 'matura-podstawowa',
    title: 'Powtórka',
    task_ids: [11, 21],
  })
  expect(view.find('.tutor-sheets__list').text()).toContain('Powtórka')
  expect(view.find('.tutor-sheets__chosen').exists()).toBe(false)
})

it('wyrzuca zadanie, a zmiana egzaminu czyści wybór', async () => {
  const view = await open()
  await pick(view, 'logarytmy')
  await pick(view, 'funkcja-kwadratowa')

  await view.find('.tutor-sheets__drop').trigger('click')
  expect(view.find('h3').text()).toBe('W arkuszu: 1 zadanie, 2 pkt')

  await view.findAll('select')[0]!.setValue('e8')
  await flushPromises()
  expect(view.find('h3').exists()).toBe(false)
})

it('pokazuje, dlaczego arkusza nie można usunąć', async () => {
  vi.mocked(tutorApi.ownSheets).mockResolvedValue([saved])
  vi.spyOn(tutorApi, 'removeSheet').mockRejectedValue(new Error('Uczeń już rozwiązywał'))
  const view = await open()

  await view.find('.tutor-sheets__list button').trigger('click')
  await flushPromises()

  expect(view.find('[role="alert"]').text()).toBe('Uczeń już rozwiązywał')
  expect(view.findAll('.tutor-sheets__list li')).toHaveLength(1)
})
