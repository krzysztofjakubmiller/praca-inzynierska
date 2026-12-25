import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import BookTopics from '../BookTopics.vue'

const BOOK = {
  chapters: [
    {
      title: 'Geometria przestrzenna',
      topics: [
        { number: '6.1', title: 'Graniastosłupy' },
        { number: '6.2', title: 'Ostrosłupy' },
      ],
    },
    { title: 'Zadania na dowodzenie', topics: [{ number: '8.1', title: 'Zadania na dowodzenie' }] },
  ],
  stations: { bryly: ['6.1', '6.2'] },
}

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => Response.json(BOOK)),
  )
})

async function open(marked: string[]) {
  const view = mount(BookTopics, {
    props: {
      modelValue: marked,
      'onUpdate:modelValue': (value: string[]) => view.setProps({ modelValue: value }),
    },
  })
  await flushPromises()
  const chapter = view.find<HTMLInputElement>('.book__row--chapter input')
  return { view, chapter }
}

it('zaznacza i odznacza cały dział jednym kliknięciem', async () => {
  const { view, chapter } = await open(['8.1'])

  await chapter.setValue(true)
  expect(view.props('modelValue')).toEqual(['8.1', '6.1', '6.2'])
  expect(view.text()).toContain('Zrobione (1 z 1): Bryły')

  await chapter.setValue(false)
  expect(view.props('modelValue')).toEqual(['8.1'])
  expect(view.text()).toContain('jeszcze żadna')
})

it('pokazuje dział zaznaczony częściowo i brakujący temat, a kliknięcie działu go uzupełnia', async () => {
  const { view, chapter } = await open(['6.1'])

  expect(chapter.element.indeterminate).toBe(true)
  expect(view.text()).toContain('Bryły: brakuje 6.2')

  await chapter.setValue(true)
  expect(view.props('modelValue')).toEqual(['6.1', '6.2'])
  expect(chapter.element.indeterminate).toBe(false)
  expect(chapter.element.checked).toBe(true)
})

it('pisze, gdy spisu nie da się wczytać', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response('', { status: 500 })),
  )
  const { view } = await open([])

  expect(view.get('[role="alert"]').text()).toBe('Nie udało się wczytać spisu tematów.')
})
