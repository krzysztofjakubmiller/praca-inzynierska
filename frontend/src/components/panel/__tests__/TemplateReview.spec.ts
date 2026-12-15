import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import TemplateReview from '../TemplateReview.vue'
import { panelApi, type TemplateDetails } from '@/panel/api'

const ORIGINAL = {
  variant: null,
  content: 'Liczba $2^{3} \\cdot 2^{4}$ jest równa',
  choices: { A: '$2^{7}$', B: '$2^{12}$' },
  figures: null,
  answer: 'A',
  scoring: null,
}

function details(changes: Partial<TemplateDetails> = {}): TemplateDetails {
  return {
    body: { params: { a: { from: 2, to: 5 } } },
    ai_body: null,
    read_method: 'inne-ai',
    read_model: 'claude-opus-5-5',
    review_status: 'do-sprawdzenia',
    check_result: { passed: true, problems: [], successful: 180, draws: 200, distinct: 40 },
    preview: [ORIGINAL, { ...ORIGINAL, variant: { a: 3 }, content: 'Liczba $3^{3}$' }],
    comments: [],
    ...changes,
  }
}

async function shown(loaded: TemplateDetails | null) {
  vi.spyOn(panelApi, 'template').mockResolvedValue(loaded)
  const wrapper = mount(TemplateReview, { props: { taskId: 30, exam: 'matura-podstawowa' } })
  await flushPromises()
  return wrapper
}

function button(wrapper: Awaited<ReturnType<typeof shown>>, name: string) {
  return wrapper.findAll('button').find((button) => button.text() === name)!
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('TemplateReview', () => {
  it('invites to paste a template when the task has none', async () => {
    const wrapper = await shown(null)

    expect(wrapper.text()).toContain('Zadanie nie ma szablonu')
    expect(button(wrapper, 'Zaakceptuj').attributes('disabled')).toBeDefined()
  })

  it('shows the check result and the original next to variants', async () => {
    const wrapper = await shown(details())

    expect(wrapper.text()).toContain('spełniło warunki: 180 z 200 losowań · różnych wariantów: 40')
    const titles = wrapper.findAll('.preview h3').map((title) => title.text())
    expect(titles).toEqual(['Oryginał', 'a = 3'])
    expect(button(wrapper, 'Zaakceptuj').attributes('disabled')).toBeUndefined()
  })

  it('lists problems and blocks accepting a failing template', async () => {
    const failing = { passed: false, problems: ['klucz B zamiast A'] }
    const wrapper = await shown(details({ check_result: failing }))

    expect(wrapper.text()).toContain('klucz B zamiast A')
    expect(button(wrapper, 'Zaakceptuj').attributes('disabled')).toBeDefined()
  })

  it('accepts the template', async () => {
    const wrapper = await shown(details())
    const accept = vi
      .spyOn(panelApi, 'acceptTemplate')
      .mockResolvedValue(details({ review_status: 'sprawdzone' }))

    await button(wrapper, 'Zaakceptuj').trigger('click')
    await flushPromises()

    expect(accept).toHaveBeenCalledWith(30)
    expect(wrapper.text()).toContain('Szablon zaakceptowany')
    expect(button(wrapper, 'Zaakceptuj').attributes('disabled')).toBeDefined()
  })

  it('leaves the task without a variant', async () => {
    const wrapper = await shown(details())
    const leave = vi
      .spyOn(panelApi, 'templateWithoutVariant')
      .mockResolvedValue(details({ review_status: 'bez-wariantu' }))

    await button(wrapper, 'Bez wariantu').trigger('click')
    await flushPromises()

    expect(leave).toHaveBeenCalledWith(30)
    expect(wrapper.find('.panel__status').text()).toBe('bez wariantu')
    expect(button(wrapper, 'Bez wariantu').attributes('disabled')).toBeDefined()
  })

  it('sends the edited JSON and rejects a broken one before sending', async () => {
    const wrapper = await shown(details())
    const save = vi.spyOn(panelApi, 'saveTemplate').mockResolvedValue(details())

    await wrapper.find('textarea').setValue('{"params": ')
    await button(wrapper, 'Sprawdź i zapisz').trigger('click')
    await flushPromises()

    expect(save).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Szablon: niepoprawny JSON')

    await wrapper.find('textarea').setValue('{"params": {}}')
    await button(wrapper, 'Sprawdź i zapisz').trigger('click')
    await flushPromises()

    expect(save).toHaveBeenCalledWith(30, { params: {} })
  })

  it('puts template fields in reading order', async () => {
    const body = { original: { a: 2 }, answer: 'A', params: { a: { from: 2, to: 5 } } }
    const wrapper = await shown(details({ body }))

    const text = (wrapper.find('textarea').element as HTMLTextAreaElement).value
    expect(Object.keys(JSON.parse(text))).toEqual(['params', 'answer', 'original'])
  })

  it('shows the AI copy when the template was fixed by hand', async () => {
    const wrapper = await shown(details({ ai_body: { params: {} } }))

    expect(wrapper.find('details summary').text()).toBe('Szablon od AI przed poprawkami')
  })

  it('saves a comment on one variant and lists it under the template', async () => {
    const wrapper = await shown(details())
    const comment = {
      id: 7,
      variant: { a: 3 },
      whole_template: false,
      text: 'za mało różni się od oryginału',
      done: false,
      created_at: '2026-12-14T10:30:00Z',
    }
    const add = vi.spyOn(panelApi, 'addTemplateComment').mockResolvedValue([comment])
    const mark = vi
      .spyOn(panelApi, 'markTemplateComment')
      .mockResolvedValue([{ ...comment, done: true }])

    await wrapper.findAll('.preview > li')[1]!.find('button').trigger('click')
    await wrapper.find('.preview__comment textarea').setValue('za mało różni się od oryginału')
    await wrapper.find('.preview__comment').trigger('submit')
    await flushPromises()

    expect(add).toHaveBeenCalledWith(30, {
      variant: { a: 3 },
      whole_template: false,
      text: 'za mało różni się od oryginału',
    })
    expect(wrapper.find('.preview__comment').exists()).toBe(false)
    expect(wrapper.find('.comments').text()).toContain('a = 3')

    await wrapper.find('.comments input').setValue(true)
    await flushPromises()

    expect(mark).toHaveBeenCalledWith(7, true)
    expect(wrapper.find('.comments__done').exists()).toBe(true)
  })

  it('saves a comment on the whole template apart from the original', async () => {
    const wrapper = await shown(details())
    const comment = {
      id: 8,
      variant: null,
      whole_template: true,
      text: 'odpowiedź zawsze w tym samym miejscu',
      done: false,
      created_at: '2026-12-15T10:30:00Z',
    }
    const add = vi.spyOn(panelApi, 'addTemplateComment').mockResolvedValue([comment])

    await button(wrapper, 'Komentarz do szablonu').trigger('click')
    await wrapper.find('.preview__comment textarea').setValue(comment.text)
    await wrapper.find('.preview__comment').trigger('submit')
    await flushPromises()

    expect(add).toHaveBeenCalledWith(30, {
      variant: null,
      whole_template: true,
      text: comment.text,
    })
    expect(wrapper.find('.comments').text()).toContain('Cały szablon')
  })
})
