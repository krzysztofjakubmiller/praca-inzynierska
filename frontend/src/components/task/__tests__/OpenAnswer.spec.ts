import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import OpenAnswer from '../OpenAnswer.vue'
import type { PracticeTask as Task } from '@/practice'

vi.mock('@/mathKeyboard', () => ({ loadMathLive: () => Promise.resolve() }))
vi.mock('@/photo', () => ({
  readPhoto: () =>
    Promise.resolve({ picture: { image: 'aGVq', image_type: 'image/jpeg' }, preview: 'blob:1' }),
}))

const TASK: Task = {
  id: 9,
  exam: 'matura-podstawowa',
  topic: 'liczby-rzeczywiste',
  topic_name: 'Liczby rzeczywiste',
  topic_number: 3,
  number_in_topic: 1,
  source: 'Maj',
  year: 2026,
  formula: 2023,
  number: 12,
  subnumber: 1,
  max_points: 2,
  content: 'Uzupełnij zdania.',
  answer_format: 'otwarte',
  choices: null,
  connector: null,
  figures: null,
  results: [
    { part: '1', kind: 'liczba', points: 1 },
    { part: '2', kind: 'przedzial', points: 1 },
  ],
}

function serverReads(...latex: (string | null)[]) {
  const fetch = vi.fn<typeof globalThis.fetch>()
  for (const read of latex) {
    fetch.mockResolvedValueOnce(new Response(JSON.stringify({ latex: read }), { status: 200 }))
  }
  vi.stubGlobal('fetch', fetch)
  return fetch
}

// W jsdom math-field to zwykły element bez MathLive, więc wpis to ustawienie value i zdarzenie
// input, jak przy pisaniu w edytorze.
async function type(field: ReturnType<ReturnType<typeof mount>['find']>, text: string) {
  ;(field.element as HTMLInputElement).value = text
  await field.trigger('input')
  await vi.advanceTimersByTimeAsync(400)
  await flushPromises()
}

beforeEach(() => vi.useFakeTimers())

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('OpenAnswer', () => {
  it('has one field per part and sends only when every entry was read', async () => {
    serverReads('6{,}38', null, '\\left(-3, 1\\right)')
    const wrapper = mount(OpenAnswer, { props: { task: TASK, sent: false } })
    await flushPromises()
    const [first, second] = wrapper.findAll('math-field')

    expect(wrapper.findAll('label[for]').map((found) => found.text())).toEqual([
      'Część 1 (1 pkt)',
      'Część 2 (1 pkt)',
    ])
    await type(first!, '6{,}38')
    await type(second!, '(-3;1')
    expect(wrapper.text()).toContain('Nie rozumiem tego zapisu')
    expect(wrapper.vm.ready).toBe(false)

    await type(second!, '\\left(-3;1\\right)')
    expect(wrapper.vm.ready).toBe(true)
    wrapper.vm.send()

    expect(wrapper.emitted('done')![0]).toEqual([
      { answers: ['6{,}38', '(-3;1)'] },
    ])
  })

  it('marks each checked result as right or wrong', async () => {
    const wrapper = mount(OpenAnswer, { props: { task: TASK, sent: true, correct: [true, false] } })
    await flushPromises()

    const fields = wrapper.findAll('math-field')
    expect(fields[0]!.classes()).toContain('answer-input__field--correct')
    expect(fields[1]!.classes()).toContain('answer-input__field--wrong')
    expect(wrapper.text()).toContain('✓ dobrze')
    expect(wrapper.text()).toContain('✗ źle')
  })

  it('names the fields of several results without parts', () => {
    const results: Task['results'] = [
      { label: 'Objętość', kind: 'liczba' },
      { label: 'Pole powierzchni całkowitej', kind: 'liczba' },
    ]
    const wrapper = mount(OpenAnswer, { props: { task: { ...TASK, results }, sent: false } })

    expect(wrapper.findAll('label[for]').map((found) => found.text())).toEqual([
      'Objętość',
      'Pole powierzchni całkowitej',
    ])
  })

  it('takes a photo instead of the typed results until it is removed or sent', async () => {
    const wrapper = mount(OpenAnswer, { props: { task: TASK, sent: false } })
    const input = wrapper.find('input[type="file"]')
    Object.defineProperty(input.element, 'files', { value: [new File(['x'], 'kartka.jpg')] })
    await input.trigger('change')
    await flushPromises()

    expect(wrapper.find('math-field').exists()).toBe(false)
    expect(wrapper.vm.ready).toBe(true)
    wrapper.vm.send()
    expect(wrapper.emitted('done')![0]).toMatchObject([{ photo: { picture: { image: 'aGVq' } } }])

    await wrapper.setProps({ sent: true })
    expect(wrapper.vm.ready).toBe(false)
    expect(wrapper.find('img').exists()).toBe(true)
    expect(wrapper.text()).not.toContain('Usuń zdjęcie')

    await wrapper.setProps({ sent: false })
    await wrapper.findAll('button').find((item) => item.text() === 'Usuń zdjęcie')!.trigger('click')
    expect(wrapper.findAll('math-field')).toHaveLength(2)
  })

  it('has no field for a proof, which goes to AI as a photo or in the chat', async () => {
    const wrapper = mount(OpenAnswer, { props: { task: { ...TASK, results: [] }, sent: false } })

    expect(wrapper.find('math-field').exists()).toBe(false)
    await wrapper.find('button').trigger('click')
    expect(wrapper.emitted('write')).toHaveLength(1)
  })
})
