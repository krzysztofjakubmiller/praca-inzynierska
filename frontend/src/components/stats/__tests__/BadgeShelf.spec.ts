import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import BadgeShelf from '../BadgeShelf.vue'

it('shows the badges within reach and dims the missing ones', () => {
  const wrapper = mount(BadgeShelf, { props: { earned: ['pierwszy-kurs'] } })
  const items = wrapper.findAll('li')

  expect(items).toHaveLength(4)
  expect(wrapper.findAll('li svg')).toHaveLength(4)
  expect(wrapper.findAll('.badges__item--missing')).toHaveLength(3)
  expect(wrapper.text()).not.toContain('Pusty peron')
  expect(items[0]!.text()).toContain('Zdobyta:')
  expect(items[1]!.text()).toContain('Do zdobycia:')
})

it('reveals the next badges after the one they wait for', () => {
  const wrapper = mount(BadgeShelf, { props: { earned: ['pierwszy-kurs', 'pol-trasy'] } })

  expect(wrapper.text()).toContain('Pusty peron')
  expect(wrapper.text()).not.toContain('Linia przejechana')
})
