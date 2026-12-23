import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import TutorStudentView from '../TutorStudentView.vue'
import TutorView from '../TutorView.vue'
import TutorLink from '@/components/account/TutorLink.vue'
import { profile, type Profile } from '@/profile'
import { tutorApi } from '@/tutor'

type Api = (typeof import('@/tutor'))['tutorApi']

vi.mock('@/profile', async (original) => ({
  ...(await original<typeof import('@/profile')>()),
  refreshProfile: vi.fn<() => Promise<void>>(async () => {}),
}))

vi.mock('@/tutor', () => ({
  tutorApi: {
    myTutor: vi.fn<Api['myTutor']>(),
    link: vi.fn<Api['link']>(),
    unlink: vi.fn<Api['unlink']>(),
    newCode: vi.fn<Api['newCode']>(),
    students: vi.fn<Api['students']>(),
    student: vi.fn<Api['student']>(),
    stats: vi.fn<Api['stats']>(),
    sheets: vi.fn<Api['sheets']>(),
    data: vi.fn<Api['data']>(),
    briefs: vi.fn<Api['briefs']>(),
    writeBrief: vi.fn<Api['writeBrief']>(),
    removeBrief: vi.fn<Api['removeBrief']>(),
    saveTopics: vi.fn<Api['saveTopics']>(),
    saveLesson: vi.fn<Api['saveLesson']>(),
    homework: vi.fn<Api['homework']>(),
    assign: vi.fn<Api['assign']>(),
    removeHomework: vi.fn<Api['removeHomework']>(),
    rename: vi.fn<Api['rename']>(),
    remove: vi.fn<Api['remove']>(),
  },
}))

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(tutorApi.students).mockResolvedValue([
    { id: 3, label: 'ola@example.com', nickname: null },
  ])
})

async function open(isTutor: boolean) {
  profile.value = { is_tutor: isTutor, exams: [] } as unknown as Profile
  const page = { template: '<div />' }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      ...['basic-matura', 'extended-matura', 'e8-exam'].map((name) => ({
        path: `/${name}`,
        name,
        component: page,
      })),
      { path: '/korepetytor/arkusze', name: 'tutor-sheets', component: page },
      { path: '/korepetytor/:id', name: 'tutor-student', component: page },
    ],
  })
  const view = mount(TutorView, { global: { plugins: [router] } })
  await flushPromises()
  return view
}

it('pokazuje nowy kod i listę uczniów korepetytora', async () => {
  vi.mocked(tutorApi.newCode).mockResolvedValue({
    code: 'K7M2QX',
    expires_at: '2026-12-21T22:00:00Z',
  })
  const view = await open(true)

  await view.find('button').trigger('click')
  await flushPromises()

  expect(view.text()).toContain('K7M2QX')
  expect(view.text()).toContain('ola@example.com')
})

it('odłącza ucznia z listy', async () => {
  vi.mocked(tutorApi.remove).mockResolvedValue(undefined)
  const view = await open(true)

  await view
    .findAll('button')
    .find((button) => button.text() === 'Odłącz')!
    .trigger('click')
  await flushPromises()

  expect(tutorApi.remove).toHaveBeenCalledWith(3)
  expect(view.text()).not.toContain('ola@example.com')
})

it('bez roli korepetytora nie pyta o uczniów', async () => {
  const view = await open(false)

  expect(view.text()).toContain('To konto nie ma roli korepetytora.')
  expect(tutorApi.students).not.toHaveBeenCalled()
})

it('uczeń łączy konto kodem i widzi odmowę serwera', async () => {
  vi.mocked(tutorApi.myTutor).mockResolvedValue({ tutor: null })
  vi.mocked(tutorApi.link)
    .mockRejectedValueOnce(new Error('Zły albo nieaktualny kod.'))
    .mockResolvedValueOnce({ tutor: 'korepetytor@example.com' })
  const link = mount(TutorLink)
  await flushPromises()

  await link.find('input').setValue('zlykod')
  await link.find('form').trigger('submit')
  await flushPromises()
  expect(link.find('[role="alert"]').text()).toBe('Zły albo nieaktualny kod.')

  await link.find('input').setValue('k7m2qx')
  await link.find('form').trigger('submit')
  await flushPromises()
  expect(tutorApi.link).toHaveBeenLastCalledWith('k7m2qx')
  expect(link.text()).toContain('korepetytor@example.com')
})

it('pokazuje korepetytorowi postęp, arkusze i briefy ucznia', async () => {
  vi.mocked(tutorApi.student).mockResolvedValue({
    id: 3,
    label: 'ola@example.com',
    nickname: 'Ola z 3b',
    exams: ['matura-podstawowa'],
    lesson_weekday: null,
    studied_topics: {},
    topics: { 'matura-podstawowa': [{ code: 'potegi', name: 'Potęgi' }] },
  })
  vi.mocked(tutorApi.saveTopics).mockResolvedValue({
    studied_topics: { 'matura-podstawowa': ['potegi'] },
  })
  vi.mocked(tutorApi.stats).mockResolvedValue({
    today: '2026-12-20',
    days: [...Array<number>(130).fill(0), ...Array<number>(10).fill(2)],
    recent_score: 0.64,
    reviews_ahead: [],
    overdue: 3,
    badges: { solved: true, recovered: false, sheet: true, reviews: false },
  })
  vi.mocked(tutorApi.sheets).mockResolvedValue([
    {
      id: 6,
      source: 'Maj',
      year: 2026,
      month: 5,
      formula: 2023,
      variant_number: null,
      variant_name: null,
      points: 30,
      max_points: 50,
      finished_at: '2026-12-20T12:00:00Z',
      used_seconds: 9000,
    },
  ])
  vi.mocked(tutorApi.briefs).mockResolvedValue({ new_talks: 0, briefs: [] })
  vi.mocked(tutorApi.homework).mockResolvedValue([])
  const page = { template: '<div />' }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/korepetytor', name: 'tutor', component: page }],
  })
  const view = mount(TutorStudentView, { props: { id: '3' }, global: { plugins: [router] } })
  await flushPromises()

  expect(view.text()).toContain('Ola z 3b')
  expect(view.text()).toContain('20')
  expect(view.text()).toContain('64%')
  expect(view.text()).toContain('30/50 pkt')
  expect(tutorApi.briefs).toHaveBeenCalledWith(3)
  // Koszty i treść rozmów są tylko dla korepetytora, który jest też administratorem.
  expect(tutorApi.data).not.toHaveBeenCalled()
  vi.mocked(tutorApi.data).mockRejectedValue(new Error('Nie udało się pobrać danych.'))
  profile.value = { is_tutor: true, is_admin: true, exams: [] } as unknown as Profile
  await flushPromises()
  expect(tutorApi.data).toHaveBeenCalledWith(3)
  expect(view.text()).toContain('Nie udało się pobrać danych.')

  const topics = view.findAll('form').find((form) => form.find('input[value="potegi"]').exists())!
  await topics.find('input[value="potegi"]').setValue(true)
  await topics.trigger('submit')
  await flushPromises()
  expect(tutorApi.saveTopics).toHaveBeenCalledWith(3, { 'matura-podstawowa': ['potegi'] })
  expect(view.text()).toContain('Zapisano.')
})
