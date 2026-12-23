import { beforeEach, expect, it } from 'vitest'
import { mount, type VueWrapper } from '@vue/test-utils'
import TimesTableCards from '../TimesTableCards.vue'
import TimesTableTyping from '../TimesTableTyping.vue'
import { savedMisses } from '@/timesTable'

beforeEach(() => localStorage.clear())

const showCards = () => mount(TimesTableCards, { global: { stubs: { Transition: false } } })
const press = (wrapper: VueWrapper, label: string) =>
  wrapper.find(`[aria-label="${label}"]`).trigger('click')
const counts = (wrapper: VueWrapper) =>
  wrapper.findAll('.cards__count b').map((item) => item.text())
const sides = (wrapper: VueWrapper) => wrapper.findAll('.cards__side').map((item) => item.text())

it('odwraca fiszkę stuknięciem i pokazuje na niej wynik', async () => {
  const wrapper = showCards()
  const [question, result] = sides(wrapper)
  const [a, b] = question!.split(' · ').map(Number)
  expect(Number(result)).toBe(a! * b!)

  await wrapper.find('.cards__card').trigger('click')
  expect(wrapper.find('.cards__card').attributes('aria-label')).toBe(`${question} = ${result}`)
  wrapper.unmount()
})

it('liczy umiane i nieumiane, zapisuje pomyłkę i cofa ją razem z odpowiedzią', async () => {
  const wrapper = showCards()
  await press(wrapper, 'Umiem')
  await press(wrapper, 'Jeszcze się uczę')
  expect(counts(wrapper)).toEqual(['1', '1'])
  expect(Object.values(savedMisses())).toEqual([1])

  await press(wrapper, 'Cofnij')
  expect(counts(wrapper)).toEqual(['0', '1'])
  expect(savedMisses()).toEqual({})
  wrapper.unmount()
})

it('obsługuje strzałki, a po talii powtarza tylko nieumiane', async () => {
  const wrapper = showCards()
  for (let index = 0; index < 55; index++) {
    window.dispatchEvent(
      new KeyboardEvent('keydown', { key: index < 3 ? 'ArrowLeft' : 'ArrowRight' }),
    )
  }
  await wrapper.vm.$nextTick()
  expect(wrapper.text()).toContain('Umiesz 52 z 55.')

  await wrapper
    .findAll('button')
    .find((item) => item.text().includes('(3)'))!
    .trigger('click')
  expect(wrapper.find('.cards__position').text()).toBe('1 / 3')
  wrapper.unmount()
})

async function move(wrapper: VueWrapper, distance: number) {
  const card = wrapper.find('.cards__card:not([class*="leave"])').element as HTMLElement
  card.setPointerCapture = () => {}
  card.dispatchEvent(new MouseEvent('pointerdown', { clientX: 200 }))
  card.dispatchEvent(new MouseEvent('pointermove', { clientX: 200 + distance }))
  card.dispatchEvent(new MouseEvent('pointerup', { clientX: 200 + distance }))
  await wrapper.vm.$nextTick()
}

it('przesunięcie w lewo to „jeszcze się uczę”, a krótkie nic nie zmienia', async () => {
  const wrapper = showCards()
  await move(wrapper, -40)
  expect(counts(wrapper)).toEqual(['0', '0'])
  expect(wrapper.find('.cards__card--flipped').exists()).toBe(false)
  await move(wrapper, -120)
  expect(counts(wrapper)).toEqual(['1', '0'])
  wrapper.unmount()
})

// Tuż po przesunięciu przeglądarka w telefonie nie wysyła kliknięcia, tylko samo puszczenie palca.
it('odwraca następną fiszkę od razu po przesunięciu, także gdy palec lekko drgnie', async () => {
  const wrapper = showCards()
  await move(wrapper, 120)
  await move(wrapper, 12)
  const card = wrapper.find('.cards__card:not([class*="leave"])')
  expect(card.classes()).toContain('cards__card--flipped')

  card.element.dispatchEvent(new MouseEvent('click', { detail: 1 }))
  await wrapper.vm.$nextTick()
  expect(card.classes()).toContain('cards__card--flipped')
  wrapper.unmount()
})

it('przy wpisywaniu pokazuje obok siebie złą i poprawną odpowiedź', async () => {
  const wrapper = mount(TimesTableTyping)
  const [a, b] = wrapper.find('.typing__task').text().split(' · ').map(Number)
  await wrapper.find('input').setValue('999')
  await wrapper.find('form').trigger('submit')
  expect(wrapper.text()).toContain('Twoja odpowiedź: 999')
  expect(wrapper.text()).toContain(`Poprawna odpowiedź: ${a! * b!}`)

  await wrapper.find('form').trigger('submit')
  await wrapper
    .findAll('button')
    .find((item) => item.text() === 'Nie wiem')!
    .trigger('click')
  expect(wrapper.text()).not.toContain('Twoja odpowiedź:')
  expect(wrapper.text()).toContain('Dobrze: 0 z 2')
})
