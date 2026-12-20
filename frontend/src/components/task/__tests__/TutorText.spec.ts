import { describe, expect, it } from 'vitest'
import { mount, RouterLinkStub } from '@vue/test-utils'
import TutorText from '../TutorText.vue'

const show = (text: string) =>
  mount(TutorText, { props: { text }, global: { stubs: { RouterLink: RouterLinkStub } } })

describe('odpowiedź Konduktora', () => {
  it('zamienia odnośnik do notatki na link', () => {
    const wrapper = show('Zajrzyj tu: [Ułamki](notatka:fundamenty/ulamki). Potem licz dalej.')
    const link = wrapper.findComponent(RouterLinkStub)

    expect(link.props('to')).toEqual({
      name: 'theory-note',
      params: { topic: 'fundamenty', note: 'ulamki' },
    })
    expect(wrapper.text()).toContain('Notatka: Ułamki')
    expect(wrapper.text()).not.toContain('notatka:')
  })

  it('nie pokazuje odnośnika, który jeszcze nie przyszedł do końca', () => {
    for (const end of ['(', '(nota', '(notatka:fundamenty/ula']) {
      expect(show(`Zajrzyj tu: [Ułamki]${end}`).text()).toBe('Zajrzyj tu:')
    }
  })

  it('zostawia przedziały i zwykłe nawiasy kwadratowe', () => {
    expect(show('Wektor [2; 3] przesuwa w prawo').text()).toBe('Wektor [2; 3] przesuwa w prawo')
  })
})
