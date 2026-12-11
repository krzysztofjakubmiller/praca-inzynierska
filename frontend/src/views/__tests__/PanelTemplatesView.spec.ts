import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import PanelTemplatesView from '../PanelTemplatesView.vue'
import { panelApi, type TaskSummary, type TopicTemplate } from '@/panel/api'
import router from '@/router'

const TASK: TaskSummary = {
  id: 5,
  exam: 'matura-podstawowa',
  topic: 'ciagi',
  source: 'Maj',
  year: 2025,
  formula: 2023,
  number: 7,
  subnumber: null,
  content: 'Ciąg $(a_n)$ jest określony wzorem $a_n = 3n - 2$.',
  review_status: 'sprawdzone',
  template_status: 'do-sprawdzenia',
}

const PREVIEW: TopicTemplate = {
  task_id: 5,
  source: 'Maj',
  year: 2025,
  formula: 2023,
  number: 7,
  subnumber: null,
  review_status: 'do-sprawdzenia',
  check_result: { passed: true, problems: [] },
  preview: [
    {
      variant: null,
      content: '$a_n = 3n - 2$',
      choices: null,
      figures: null,
      answer: 'B',
      scoring: null,
    },
    {
      variant: { a: 4 },
      content: '$a_n = 4n - 2$',
      choices: null,
      figures: null,
      answer: 'C',
      scoring: null,
    },
  ],
}

async function shown() {
  vi.spyOn(panelApi, 'options').mockResolvedValue([
    {
      code: 'matura-podstawowa',
      name: 'Matura podstawowa',
      topics: [{ code: 'ciagi', name: 'Ciągi', tasks: 1 }],
      sources: [],
    },
  ])
  vi.spyOn(panelApi, 'tasks').mockResolvedValue([TASK])
  await router.push({ name: 'panel-templates' })
  const wrapper = mount(PanelTemplatesView, { global: { plugins: [router] } })
  await flushPromises()
  const [exam, topic] = wrapper.findAll('select')
  await exam!.setValue('matura-podstawowa')
  await flushPromises()
  await topic!.setValue('ciagi')
  await flushPromises()
  return wrapper
}

function button(wrapper: Awaited<ReturnType<typeof shown>>, text: string) {
  return wrapper.findAll('button').find((found) => found.text().startsWith(text))!
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('PanelTemplatesView', () => {
  it('accepts every passing template of the topic and names the failing ones', async () => {
    const wrapper = await shown()
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const accept = vi
      .spyOn(panelApi, 'acceptTopicTemplates')
      .mockResolvedValue({ accepted: [5], failed: [6] })

    const accepting = button(wrapper, 'Zaakceptuj wszystkie')
    expect(accepting.text()).toContain('(1 do sprawdzenia)')
    await accepting.trigger('click')
    await flushPromises()

    expect(accept).toHaveBeenCalledWith('matura-podstawowa', 'ciagi')
    expect(wrapper.find('.panel__notice').text()).toBe(
      'Zaakceptowane: 1. Nie przeszły sprawdzania: 1 (id 6).',
    )
  })

  it('shows the original next to variants for the whole topic', async () => {
    const wrapper = await shown()
    vi.spyOn(panelApi, 'topicTemplates').mockResolvedValue([PREVIEW])

    await button(wrapper, 'Pokaż warianty tematu').trigger('click')
    await flushPromises()

    const titles = wrapper.findAll('.templates__topic h3').map((title) => title.text())
    expect(titles).toEqual(['Oryginał', 'a = 4'])
    expect(wrapper.find('.templates__topic').text()).toContain('przeszedł sprawdzanie')
  })
})
