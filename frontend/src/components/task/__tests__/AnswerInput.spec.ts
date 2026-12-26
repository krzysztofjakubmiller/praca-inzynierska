import { describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import type { ResultKind } from '@/practice'
import AnswerInput from '../AnswerInput.vue'

vi.mock('@/mathKeyboard', () => ({ loadMathLive: () => Promise.resolve() }))

async function mountField(correct?: boolean | null) {
  const wrapper = mount(AnswerInput, {
    props: {
      modelValue: '',
      kind: 'liczba',
      exam: 'e8',
      topic: 'pola',
      label: 'Twój wynik',
      correct,
    },
  })
  await flushPromises()
  return wrapper
}

describe('AnswerInput', () => {
  it('stays neutral until the answer is checked', async () => {
    for (const wrapper of [await mountField(), await mountField(null)]) {
      expect(wrapper.text()).toBe('Twój wynik')
      expect(wrapper.find('math-field').classes()).toEqual(['answer-input__field'])
    }
  })

  it('shows whether the checked answer is right', async () => {
    expect((await mountField(true)).text()).toContain('dobrze')
    expect((await mountField(false)).text()).toContain('źle')
  })

  it('zostawia wpis odczytany wcześniej po powrocie do zadania', async () => {
    const wrapper = mount(AnswerInput, {
      props: {
        modelValue: '5',
        readable: true,
        kind: 'liczba',
        exam: 'e8',
        topic: 'pola',
        label: 'Wynik',
      },
    })
    await flushPromises()
    expect(wrapper.emitted('update:readable')).toBeUndefined()
    await wrapper.setProps({ modelValue: '56' })
    expect(wrapper.emitted('update:readable')).toEqual([[null]])
    wrapper.unmount()
  })

  it('names the keyboard and shows only signs it has in the example', async () => {
    const field = async (kind: ResultKind, topic: string) => {
      const wrapper = mount(AnswerInput, {
        props: { modelValue: '', kind, exam: 'matura-rozszerzona', topic, label: 'Wynik' },
      })
      await flushPromises()
      return wrapper.find('math-field').attributes()
    }

    const price = await field('liczba', 'procenty-i-ceny')
    expect(price['data-keys']).toBe('cyfry')
    expect(price.placeholder).not.toContain('frac')
    expect((await field('liczba', 'ulamki')).placeholder).not.toContain('sqrt')
    expect((await field('liczba', 'stereometria')).placeholder).toContain('sqrt')
  })
})
