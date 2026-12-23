import { describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import ChatEditor from '../ChatEditor.vue'

vi.mock('@/mathKeyboard', () => ({ loadMathLive: () => Promise.resolve() }))

describe('ChatEditor', () => {
  it('removes a formula and joins the text around it', async () => {
    const wrapper = mount(ChatEditor, { props: { modelValue: '', placeholder: 'Napisz' } })
    await flushPromises()
    await wrapper.get('textarea').setValue('Najpierw liczę')
    await wrapper.get('[title="Dodaj wzór"]').trigger('click')
    const field = wrapper.get('math-field')
    ;(field.element as HTMLInputElement).value = 'x^2'
    await field.trigger('input')
    await wrapper.findAll('textarea')[1]!.setValue('a potem odejmuję')
    expect(wrapper.emitted('update:modelValue')!.slice(-1)).toEqual([
      ['Najpierw liczę\n$x^2$\na potem odejmuję'],
    ])

    await wrapper.get('[title="Usuń wzór"]').trigger('click')

    expect(wrapper.find('math-field').exists()).toBe(false)
    expect(wrapper.findAll('textarea')).toHaveLength(1)
    expect(wrapper.emitted('update:modelValue')!.slice(-1)).toEqual([
      ['Najpierw liczę\na potem odejmuję'],
    ])
  })
})
