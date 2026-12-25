import { flushPromises, shallowMount } from '@vue/test-utils'
import { expect, it, vi } from 'vitest'
import TutorStudentView from '../TutorStudentView.vue'
import { tutorApi } from '@/tutor'

it('udany zapis tematów usuwa komunikat o wcześniejszym błędzie', async () => {
  vi.spyOn(tutorApi, 'student').mockResolvedValue({
    id: 3,
    label: 'ola@example.com',
    nickname: null,
    exams: ['matura-podstawowa'],
    lesson_weekday: null,
    studied_topics: {},
    topics: { 'matura-podstawowa': [{ code: 'logarytmy', name: 'Logarytmy' }] },
  })
  vi.spyOn(tutorApi, 'stats').mockResolvedValue({
    today: '2026-12-25',
    days: [],
    recent_score: null,
    reviews_ahead: [],
    overdue: 0,
    badges: { solved: false, recovered: false, sheet: false, reviews: false },
  })
  vi.spyOn(tutorApi, 'sheets').mockResolvedValue([])
  vi.spyOn(tutorApi, 'saveTopics')
    .mockRejectedValueOnce(new Error('Serwer nie odpowiada.'))
    .mockResolvedValue({ studied_topics: {} })
  const view = shallowMount(TutorStudentView, { props: { id: '3' } })
  await flushPromises()

  await view.find('form').trigger('submit')
  await flushPromises()
  expect(view.find('[role="alert"]').text()).toBe('Serwer nie odpowiada.')

  await view.find('form').trigger('submit')
  await flushPromises()
  expect(view.find('[role="alert"]').exists()).toBe(false)
  expect(view.text()).toContain('Zapisano.')
})
