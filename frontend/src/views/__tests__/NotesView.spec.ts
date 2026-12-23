import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import NotesView from '../NotesView.vue'
import { profile, type Profile } from '@/profile'

vi.mock('vue-router', () => ({ useRouter: () => ({}) }))

const note = (slug: string, title: string, open = false) => ({
  slug,
  title,
  open,
  exercises: 5,
  done: 2,
})

async function show(exam: string, topics: object[]) {
  const fetch = vi.fn<typeof globalThis.fetch>()
  fetch.mockResolvedValue(new Response(JSON.stringify(topics)))
  vi.stubGlobal('fetch', fetch)
  const wrapper = mount(NotesView, {
    props: { exam },
    global: { stubs: { RouterLink: RouterLinkStub } },
  })
  await flushPromises()
  return wrapper
}

const groups = (wrapper: Awaited<ReturnType<typeof show>>) =>
  wrapper.findAll('.notes__line').map((title) => title.text())

beforeEach(() => {
  profile.value = { exams: ['matura-podstawowa'] } as Profile
})
afterEach(() => vi.unstubAllGlobals())

it('gościowi pokazuje na górze otwarte notatki, a przy reszcie prosi o zalogowanie', async () => {
  profile.value = null
  const wrapper = await show('matura-podstawowa', [
    { topic: 'logarytmy', notes: [note('logarytmy', 'Logarytmy')] },
    { topic: 'fundamenty', notes: [note('ulamki', 'Ułamki', true)] },
  ])

  expect(groups(wrapper)).toEqual(['Otwarte bez konta', 'Fundamenty', 'Linia Liczbowa'])
  expect(wrapper.findAll('.notes__count').map((count) => count.text())).toEqual(['po zalogowaniu'])
  expect(wrapper.findAll('.notes__exam')).toHaveLength(3)
})

it('układa notatki liniami mapy, a materiał podstawy daje na koniec', async () => {
  const wrapper = await show('matura-rozszerzona', [
    { topic: 'funkcja-kwadratowa', notes: [note('os-symetrii', 'Oś symetrii paraboli')] },
    { topic: 'logarytmy', notes: [note('logarytmy', 'Logarytmy')] },
    { topic: 'fundamenty', notes: [note('ulamki', 'Ułamki')] },
  ])

  expect(groups(wrapper)).toEqual(['Fundamenty', 'Linia Liczbowa', 'Z matury podstawowej'])
  expect(wrapper.text()).toContain('2/5')
})

it('szuka bez polskich znaków i po nazwie tematu', async () => {
  const wrapper = await show('matura-podstawowa', [
    { topic: 'funkcja-kwadratowa', notes: [note('os-symetrii', 'Oś symetrii paraboli')] },
    { topic: 'fundamenty', notes: [note('ulamki', 'Ułamki')] },
  ])

  await wrapper.find('input').setValue('ulam')
  expect(wrapper.findAll('.notes__name').map((name) => name.text())).toEqual(['Ułamki'])
  await wrapper.find('input').setValue('kwadratowa')
  expect(wrapper.findAll('.notes__name').map((name) => name.text())).toEqual(['Oś symetrii paraboli'])
  await wrapper.find('input').setValue('xyz')
  expect(wrapper.text()).toContain('Nie ma takiej notatki.')
})

it('przy E8 daje na początek ćwiczenia z liczenia, które też da się wyszukać', async () => {
  const wrapper = await show('e8', [{ topic: 'ulamki', notes: [note('okres', 'Okres')] }])
  expect(groups(wrapper)[0]).toBe('Ćwiczenia')

  await wrapper.find('input').setValue('tablicz')
  expect(wrapper.findAll('.notes__name').map((name) => name.text())).toEqual(['Tabliczka mnożenia'])
  expect(groups(await show('matura-podstawowa', []))).not.toContain('Ćwiczenia')
})
