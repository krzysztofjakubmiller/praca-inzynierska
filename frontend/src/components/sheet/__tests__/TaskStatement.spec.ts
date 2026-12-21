import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import TaskStatement from '../TaskStatement.vue'

describe('TaskStatement', () => {
  it('shows the task content with its choices', () => {
    const wrapper = mount(TaskStatement, {
      props: {
        task: {
          content: 'Wartość wyrażenia $x^2+10x+25$ dla $x=\\sqrt{2}-5$ jest równa',
          answer_format: 'wielokrotny-wybor',
          choices: { A: '$2$', B: '$\\sqrt{2}$' },
          connector: null,
          figures: null,
        },
      },
    })

    expect(wrapper.text()).toContain('Wartość wyrażenia')
    expect(wrapper.findAll('.statement__choices li')).toHaveLength(2)
  })
})
