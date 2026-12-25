import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { daysBack, duration, lastSeen, type AccountActivity } from '@/activity'
import ActivityList from '../ActivityList.vue'

const NOW = new Date(2026, 11, 25, 21, 30)

const PERSON: AccountActivity = {
  id: 9,
  label: 'Ola',
  last_seen: new Date(2026, 11, 24, 18, 0).toISOString(),
  minutes: 80,
  tasks: 5,
  correct: 3,
  days: [
    {
      day: '2026-12-24',
      minutes: 80,
      tasks: 5,
      correct: 3,
      visits: [
        { start: '16:00', end: '17:00', tasks: 4 },
        { start: '18:00', end: '18:20', tasks: 1 },
      ],
    },
  ],
}

beforeEach(() => {
  vi.useFakeTimers({ now: NOW, toFake: ['Date'] })
})
afterEach(() => {
  vi.useRealTimers()
})

describe('ActivityList', () => {
  it('shows the last visit, the tasks and the hours of each visit', async () => {
    const list = mount(ActivityList, { props: { load: async () => [PERSON] } })
    await flushPromises()

    const summary = list.get('summary').text()
    expect(summary).toContain('ostatnio: wczoraj, 18:00')
    expect(summary).toContain('5 zadań, dobrze: 3')
    expect(summary).toContain('ok. 1 h 20 min')
    const day = list.get('.activity__days li').text()
    expect(day).toContain('czwartek, 24 grudnia')
    expect(day).toContain('16:00–17:00: 4 zadania')
    expect(day).toContain('18:00–18:20: 1 zadanie')
  })

  it('asks for a week first and again after a change of dates', async () => {
    const load = vi.fn<(first: string, last: string) => Promise<AccountActivity[]>>()
    load.mockResolvedValue([])
    const list = mount(ActivityList, { props: { load } })
    await flushPromises()
    expect(load).toHaveBeenLastCalledWith('2026-12-19', '2026-12-25')

    await list.get('button').trigger('click')
    await flushPromises()

    expect(load).toHaveBeenLastCalledWith('2026-12-25', '2026-12-25')
  })

  it('shows why the list did not load', async () => {
    const load = () => Promise.reject(new Error('Serwer nie odpowiada.'))
    const list = mount(ActivityList, { props: { load } })
    await flushPromises()

    expect(list.get('[role="alert"]').text()).toBe('Serwer nie odpowiada.')
  })
})

it('describes the last visit', () => {
  expect(lastSeen(null, NOW)).toBe('jeszcze nigdy')
  expect(lastSeen(new Date(2026, 11, 25, 21, 20).toISOString(), NOW)).toBe('teraz w aplikacji')
  expect(lastSeen(new Date(2026, 11, 25, 9, 0).toISOString(), NOW)).toBe('dziś, 09:00')
  expect(lastSeen(new Date(2026, 11, 2, 9, 0).toISOString(), NOW)).toBe('2 grudnia, 09:00')
})

it('counts days back over the end of a month and writes hours', () => {
  expect(daysBack(1, new Date(2026, 11, 1))).toBe('2026-11-30')
  expect([duration(50), duration(60), duration(80)]).toEqual(['50 min', '1 h', '1 h 20 min'])
})
