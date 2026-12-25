import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import StudentBriefs from '../StudentBriefs.vue'
import { panelApi, Rejected, type Brief } from '@/panel/api'

const BRIEF: Brief = {
  id: 3,
  created_at: '2026-12-20T15:00:00+00:00',
  talks: 2,
  can: ['Liczy deltę.'],
  needs_work: [{ topic: 'Funkcja kwadratowa', problem: 'Gubi minus.' }],
  next_step: 'Trzy równania z ujemnym współczynnikiem.',
}

afterEach(() => {
  vi.restoreAllMocks()
})

async function open() {
  const wrapper = mount(StudentBriefs, { props: { studentId: 7 } })
  await flushPromises()
  return wrapper
}

describe('StudentBriefs', () => {
  it('writes a brief from new talks', async () => {
    vi.spyOn(panelApi, 'briefs').mockResolvedValue({ new_talks: 2, briefs: [] })
    const write = vi
      .spyOn(panelApi, 'writeBrief')
      .mockResolvedValue({ new_talks: 0, briefs: [BRIEF] })
    const wrapper = await open()

    await wrapper.find('button').trigger('click')
    await flushPromises()

    expect(write).toHaveBeenCalledWith(7)
    expect(wrapper.text()).toContain('Nie ma nowych rozmów.')
    expect(wrapper.text()).toContain('Funkcja kwadratowa: Gubi minus.')
    expect(wrapper.text()).toContain('Liczy deltę.')
  })

  it('lets the tutor try again when the model does not answer', async () => {
    vi.spyOn(panelApi, 'briefs').mockResolvedValue({ new_talks: 1, briefs: [] })
    vi.spyOn(panelApi, 'writeBrief').mockRejectedValue(new Rejected(['Model nie odpowiada.']))
    const wrapper = await open()

    await wrapper.find('button').trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('Model nie odpowiada.')
    expect(wrapper.find('button').attributes('disabled')).toBeUndefined()
  })

  it('pokazuje korepetytorowi błąd serwera i odblokowuje przycisk', async () => {
    const api = {
      briefs: async () => ({ new_talks: 1, briefs: [] }),
      writeBrief: async () => {
        throw new Error('Konduktor nie odpowiada.')
      },
      removeBrief: async () => ({ new_talks: 0, briefs: [] }),
    }
    const wrapper = mount(StudentBriefs, { props: { studentId: 7, api } })
    await flushPromises()

    await wrapper.find('button').trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('Konduktor nie odpowiada.')
    expect(wrapper.find('button').attributes('disabled')).toBeUndefined()
  })

  it('removes a brief only after confirmation', async () => {
    vi.spyOn(panelApi, 'briefs').mockResolvedValue({ new_talks: 0, briefs: [BRIEF] })
    const remove = vi
      .spyOn(panelApi, 'removeBrief')
      .mockResolvedValue({ new_talks: 2, briefs: [] })
    const wrapper = await open()

    await wrapper.find('article button').trigger('click')
    expect(remove).not.toHaveBeenCalled()
    await wrapper.find('.brief__remove button').trigger('click')
    await flushPromises()

    expect(remove).toHaveBeenCalledWith(7, 3)
    expect(wrapper.find('article').exists()).toBe(false)
  })
})
