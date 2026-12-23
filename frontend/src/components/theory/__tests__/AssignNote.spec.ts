import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import AssignNote from '../AssignNote.vue'
import { dayText, fieldValue, nextLesson } from '@/homework'
import { tutorApi, type TutorStudentDetails } from '@/tutor'

const TUESDAY = 1
const ola = { id: 7, label: 'ola@example.com', nickname: 'Ola z 3b' }
const jan = { id: 8, label: 'jan@example.com', nickname: null }

const details = (change: Partial<TutorStudentDetails> = {}): TutorStudentDetails => ({
  ...ola,
  exams: ['matura-podstawowa'],
  lesson_weekday: TUESDAY,
  studied_topics: {},
  topics: {},
  ...change,
})

async function open() {
  const wrapper = mount(AssignNote, {
    props: {
      exam: 'matura-podstawowa',
      topic: 'funkcja-kwadratowa',
      note: 'os-symetrii',
      title: 'Oś symetrii',
    },
    global: { stubs: { RouterLink: RouterLinkStub } },
  })
  await wrapper.vm.open()
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  vi.restoreAllMocks()
  // jsdom nie zna okien <dialog>.
  HTMLDialogElement.prototype.showModal = vi.fn<() => void>()
  vi.spyOn(tutorApi, 'students').mockResolvedValue([ola, jan])
  vi.spyOn(tutorApi, 'student').mockResolvedValue(details())
  vi.spyOn(tutorApi, 'assign').mockResolvedValue([])
})

it('zadaje otwartą notatkę wybranemu uczniowi na najbliższe zajęcia', async () => {
  const wrapper = await open()
  const students = wrapper.findAll('.assign-note__students button')
  expect(students.map((item) => item.text())).toEqual(['Ola z 3b', 'jan@example.com'])

  await students[0]!.trigger('click')
  await flushPromises()
  const lesson = fieldValue(nextLesson(TUESDAY, new Date()))
  expect(wrapper.get('input').element.value).toBe(lesson)
  await wrapper.get('form').trigger('submit')
  await flushPromises()

  expect(tutorApi.assign).toHaveBeenCalledExactlyOnceWith(7, {
    exam: 'matura-podstawowa',
    kind: 'notatka',
    item_key: 'funkcja-kwadratowa/os-symetrii',
    task_count: null,
    task_ids: [],
    message: '',
    due_at: lesson,
  })
  expect(wrapper.text()).toContain('Ola z 3b')
  expect(wrapper.text()).toContain(dayText(lesson))
})

it('wysyła dzień wpisany ręcznie', async () => {
  vi.mocked(tutorApi.student).mockResolvedValue(details({ lesson_weekday: null }))
  const wrapper = await open()
  await wrapper.get('.assign-note__students button').trigger('click')
  await flushPromises()

  expect(wrapper.get('input').element.value).toBe('')
  await wrapper.get('input').setValue('2027-01-05')
  await wrapper.get('form').trigger('submit')

  expect(vi.mocked(tutorApi.assign).mock.calls[0]![1].due_at).toBe('2027-01-05')
})

it('nie zadaje notatki z egzaminu, którego uczeń nie ma', async () => {
  vi.mocked(tutorApi.student).mockResolvedValue(details({ exams: ['e8'] }))
  const wrapper = await open()
  await wrapper.get('.assign-note__students button').trigger('click')
  await flushPromises()

  expect(wrapper.text()).toContain('nie ma u siebie tego egzaminu')
  expect(wrapper.find('button[type="submit"]').exists()).toBe(false)
})

it('po błędzie serwera zostawia formularz i pokazuje przyczynę', async () => {
  vi.mocked(tutorApi.assign).mockRejectedValue(new Error('Serwer nie odpowiada.'))
  const wrapper = await open()
  await wrapper.get('.assign-note__students button').trigger('click')
  await flushPromises()
  await wrapper.get('form').trigger('submit')
  await flushPromises()

  expect(wrapper.get('[role="alert"]').text()).toBe('Serwer nie odpowiada.')
  expect(wrapper.find('form').exists()).toBe(true)
})
