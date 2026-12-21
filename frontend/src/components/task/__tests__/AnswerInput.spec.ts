import { describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import AnswerInput from '../AnswerInput.vue'

vi.mock('@/mathKeyboard', () => ({ loadMathLive: () => Promise.resolve() }))

async function mountField(correct?: boolean | null) {
  const wrapper = mount(AnswerInput, {
    props: { modelValue: '', kind: 'liczba', label: 'Twój wynik', correct },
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
})
