import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import PanelAccountsView from '../PanelAccountsView.vue'
import { panelApi, type AccountDetails, type AccountSummary, type AiUsage } from '@/panel/api'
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
  briefs: 0,
  brief_cost: 0,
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

const USAGE: AiUsage = {
  kinds: [
    {
      kind: 'pytanie',
      requests: 4,
      cost: 0.004,
      input_tokens: 20000,
      output_tokens: 2000,
      seconds: 4.2,
    },
  ],
  days: [{ day: '2026-12-22', requests: 4, cost: 0.004, solutions: 12, points: 9, max_points: 15 }],
}

const DETAILS: AccountDetails = {
  ...USAGE,
  summary: OLA,
  requests: [
    {
      id: 7,
      created_at: '2026-12-22T10:00:00+00:00',
      kind: 'pytanie',
      exercise_key: null,
      task: {
        id: 3,
        source: 'Maj',
        year: 2026,
        month: 5,
        formula: 2023,
        number: 10,
        subnumber: null,
      },
      photo: false,
      text: 'Jak zacząć?',
      reply: 'Policz deltę.',
      model: 'model',
      input_tokens: 5000,
      output_tokens: 500,
      cost: 0.001,
      seconds: 4.2,
      feedback: 'pomoglo',
      feedback_comment: null,
    },
  ],
  solutions: [],
  weeks: [],
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('PanelAccountsView', () => {
  it('lists accounts and shows all data of the opened one', async () => {
    vi.spyOn(panelApi, 'accounts').mockResolvedValue([JAN, OLA])
    vi.spyOn(panelApi, 'aiUsage').mockResolvedValue(USAGE)
    const load = vi.spyOn(panelApi, 'accountData').mockResolvedValue(DETAILS)
    await router.push({ name: 'panel-accounts' })
    const wrapper = mount(PanelAccountsView, { global: { plugins: [router] } })
    await flushPromises()

    const names = () => wrapper.findAll('.account__name').map((name) => name.text())
    expect(names()).toEqual(['ola@example.com', 'jan@example.com'])
    // Cztery pytania za 0,004 $ to 1 $ za tysiąc.
    expect(wrapper.find('.usage tbody').text()).toContain('0,0040 $1 $')
    expect(load).not.toHaveBeenCalled()

    const ola = wrapper.find('details')
    await ola.trigger('toggle')
    await flushPromises()
    expect(load).toHaveBeenCalledExactlyOnceWith(1)
    expect(ola.text()).toContain('Matura podstawowa 2027')
    expect(ola.text()).toContain('1 z 2 zaczętych')
    expect(ola.text()).toContain('Maj 2026, zad. 10')
    expect(ola.text()).toContain('Jak zacząć?')
    expect(ola.text()).toContain('Policz deltę.')
    expect(ola.text()).toContain('uczniowi pomogło')

    await wrapper.find('select').setValue('ai_cost')
    expect(names()).toEqual(['jan@example.com', 'ola@example.com'])
  })

  it('sends a trial weekly mail about the opened account', async () => {
    vi.spyOn(panelApi, 'accounts').mockResolvedValue([OLA])
    vi.spyOn(panelApi, 'aiUsage').mockResolvedValue(USAGE)
    vi.spyOn(panelApi, 'accountData').mockResolvedValue(DETAILS)
    const send = vi
      .spyOn(panelApi, 'sendWeeklyTrial')
      .mockResolvedValue({ email: 'admin@example.com' })
    const wrapper = mount(PanelAccountsView, { global: { plugins: [router] } })
    await flushPromises()
    await wrapper.find('details').trigger('toggle')
    await flushPromises()

    const button = wrapper.findAll('button').find((item) => item.text().startsWith('Wyślij próbny'))
    await button!.trigger('click')
    await flushPromises()

    expect(send).toHaveBeenCalledExactlyOnceWith(1)
    expect(wrapper.text()).toContain('Wysłano na admin@example.com.')
  })
})
