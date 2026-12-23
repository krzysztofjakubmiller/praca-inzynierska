import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import PanelAccountsView from '../PanelAccountsView.vue'
import { panelApi, type AccountSummary } from '@/panel/api'
import router from '@/router'

const OLA: AccountSummary = {
  id: 1,
  label: 'ola@example.com',
  created_at: '2026-12-01T10:00:00+00:00',
  last_active: '2026-12-22T10:00:00+00:00',
  google: true,
  is_admin: false,
  is_tutor: false,
  tutor: null,
  exams: ['matura-podstawowa'],
  exam_year: 2027,
  target_percent: 80,
  ai_cost: 0.004,
  ai_recent_cost: 0.001,
  ai_questions: 3,
  ai_shown_solutions: 1,
  ai_grades: 2,
  ai_ratings: 0,
  ai_good_feedback: 1,
  ai_bad_feedback: 0,
  solutions: 40,
  recent_solutions: 12,
  tasks: 35,
  points: 30,
  max_points: 60,
  sheets_started: 2,
  sheets_finished: 1,
  exercises: 5,
  exercises_correct: 4,
  review_cards: 20,
  homework: 0,
}

const JAN: AccountSummary = {
  ...OLA,
  id: 2,
  label: 'jan@example.com',
  last_active: null,
  exams: [],
  exam_year: null,
  ai_cost: 0.02,
  ai_questions: 9,
  points: 0,
  max_points: 0,
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('PanelAccountsView', () => {
  it('lists accounts with AI cost, questions and the rest of the data', async () => {
    vi.spyOn(panelApi, 'accounts').mockResolvedValue([JAN, OLA])
    await router.push({ name: 'panel-accounts' })
    const wrapper = mount(PanelAccountsView, { global: { plugins: [router] } })
    await flushPromises()

    const names = () => wrapper.findAll('.account__name').map((name) => name.text())
    expect(names()).toEqual(['ola@example.com', 'jan@example.com'])
    expect(wrapper.text()).toContain('0,024 $')
    expect(wrapper.text()).toContain('pytania: 12')

    const [ola, jan] = wrapper.findAll('details')
    expect(ola!.text()).toContain('Matura podstawowa 2027')
    expect(ola!.text()).toContain('50%')
    expect(ola!.text()).toContain('1 z 2 zaczętych')
    expect(jan!.text()).toContain('nie wybrano')
    expect(jan!.text()).toContain('nigdy')

    await wrapper.find('select').setValue('ai_cost')
    expect(names()).toEqual(['jan@example.com', 'ola@example.com'])
  })
})
