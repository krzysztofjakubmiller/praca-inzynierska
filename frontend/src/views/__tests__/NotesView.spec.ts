import { afterEach, expect, it, vi } from 'vitest'
import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import NotesView from '../NotesView.vue'

vi.mock('vue-router', () => ({ useRouter: () => ({}) }))

const note = (slug: string, title: string) => ({ slug, title, exercises: 5, done: 2 })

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

afterEach(() => vi.unstubAllGlobals())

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
