import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import TopicTasksView from '../TopicTasksView.vue'
import type { TopicTask, TopicTasks } from '@/practice'
import router from '@/router'

const TASK: TopicTask = {
  id: 40,
  number_in_topic: 1,
  source: 'Maj',
  year: 2025,
  formula: 2023,
  number: 7,
  subnumber: null,
  max_points: 2,
  points: null,
  due: null,
  filters: [],
}

const DATA: TopicTasks = {
  topic: { code: 'logarytmy', name: 'Logarytmy', number: 3 },
  filters: [
    { code: 'wzory', name: 'Wzory' },
    { code: 'rownania', name: 'Równania' },
  ],
  tasks: [
    { ...TASK, filters: ['wzory'] },
    { ...TASK, id: 41, number_in_topic: 2, number: 3, points: 1, due: '2099-01-05T06:00:00Z' },
    {
      ...TASK,
      id: 42,
      number_in_topic: 3,
      year: 2024,
      points: 0,
      due: new Date().toISOString(),
      filters: ['rownania', 'wzory'],
    },
  ],
}

afterEach(() => {
  vi.unstubAllGlobals()
})

async function open() {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(DATA))))
  await router.push({ name: 'topic-tasks', params: { exam: 'matura-podstawowa', topic: 'logarytmy' } })
  const wrapper = mount(TopicTasksView, {
    props: { exam: 'matura-podstawowa', topic: 'logarytmy' },
    global: { plugins: [router] },
  })
  await flushPromises()
  return wrapper
}

describe('TopicTasksView', () => {
  it('lists tasks with their number, source, result and review day', async () => {
    const wrapper = await open()

    expect(wrapper.find('h1').text()).toBe('3. Logarytmy')
    const rows = wrapper
      .findAll('.topic-tasks__row')
      .map((row) => row.findAll('strong, span').map((part) => part.text()))
    expect(rows).toEqual([
      ['3.1', 'Maj 2025, zad. 7', 'nierobione', ''],
      ['3.2', 'Maj 2025, zad. 3', '1 z 2 pkt', 'wraca 5 sty'],
      ['3.3', 'Maj 2024, zad. 7', 'źle', 'powtórka dziś'],
    ])
    expect(wrapper.find('.topic-tasks__row').attributes('href')).toBe(
      '/matura-podstawowa/cwicz/logarytmy/40',
    )
  })

  it('shows the same tasks as tiles in the matrix', async () => {
    const wrapper = await open()

    await wrapper.findAll('button').find((button) => button.text() === 'Macierz')!.trigger('click')

    const tiles = wrapper.findAll('.topic-tasks__tile')
    expect(tiles.map((tile) => tile.text())).toEqual(['1', '2', '3'])
    expect(tiles[2]!.find('.topic-tasks__dot').exists()).toBe(true)
    expect(tiles[1]!.attributes('href')).toBe('/matura-podstawowa/cwicz/logarytmy/41')
  })

  it('shows only tasks from the chosen filters and keeps their numbers', async () => {
    const wrapper = await open()

    const button = wrapper.findAll('.topic-tasks__filters button').find((item) => item.text() === 'Wzory')!
    await button.trigger('click')
    await flushPromises()

    expect(button.attributes('aria-pressed')).toBe('true')
    expect(wrapper.findAll('.topic-tasks__number').map((number) => number.text())).toEqual([
      '3.1',
      '3.3',
    ])
    expect(wrapper.find('.topic-tasks__count').text()).toBe('2 zadania z 3')
    expect(router.currentRoute.value.query).toEqual({ filtry: 'wzory' })
    expect(wrapper.find('.topic-tasks__row').attributes('href')).toBe(
      '/matura-podstawowa/cwicz/logarytmy/40?filtry=wzory',
    )
  })
})
