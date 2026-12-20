import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import BadgeShelf from '../BadgeShelf.vue'

it('shows every badge with its drawing and dims the missing ones', () => {
  const wrapper = mount(BadgeShelf, { props: { earned: ['pierwszy-kurs'] } })
  const items = wrapper.findAll('li')

  expect(items).toHaveLength(8)
  expect(wrapper.findAll('li svg')).toHaveLength(8)
  expect(wrapper.findAll('.badges__item--missing')).toHaveLength(7)
  expect(items[0]!.text()).toContain('Zdobyta:')
  expect(items[1]!.text()).toContain('Do zdobycia:')
})
