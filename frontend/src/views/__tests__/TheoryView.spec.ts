import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import TheoryView from '../TheoryView.vue'
import { profile, type Profile } from '@/profile'
import type { Note } from '@/theory'

vi.mock('vue-router', () => ({ useRouter: () => ({}) }))

const note: Note = {
  title: 'Postacie funkcji kwadratowej',
  lead: 'Trzy zapisy jednej funkcji.',
  position: 1,
  count: 5,
  next: null,
  sections: [],
  exercises: [],
  practice: [],
}

async function show() {
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof globalThis.fetch>(async (url) => {
      const summary = { slug: 'postacie', title: note.title, open: false, exercises: 0, done: 0 }
      return new Response(JSON.stringify(String(url).endsWith('/postacie') ? note : [summary]))
    }),
  )
  const wrapper = mount(TheoryView, {
    props: { exam: 'matura-podstawowa', topic: 'funkcja-kwadratowa', note: 'postacie' },
    global: { stubs: { RouterLink: RouterLinkStub } },
  })
  await flushPromises()
  return wrapper
}

afterEach(() => {
  profile.value = null
  vi.unstubAllGlobals()
  document.documentElement.className = ''
})

it('strzałka u góry prowadzi do listy notatek', async () => {
  const back = (await show()).get('.theory__back')

  expect(back.attributes('href')).toBe('/matura-podstawowa/teoria')
  expect(back.text()).toBe('Notatki')
})

it('drukuje notatkę w kolorze albo czarno-biało', async () => {
  const print = vi.fn<() => void>()
  vi.stubGlobal('print', print)
  const wrapper = await show()
  const gray = () => document.documentElement.classList.contains('print-grayscale')
  const [color, blackAndWhite] = wrapper.findAll('.print__button')

  expect(color!.text()).toBe('Drukuj notatkę w kolorze')
  await color!.trigger('click')
  expect(gray()).toBe(false)

  expect(blackAndWhite!.text()).toBe('Drukuj notatkę czarno-biało')
  await blackAndWhite!.trigger('click')
  expect(gray()).toBe(true)
  expect(print).toHaveBeenCalledTimes(2)
})

it('tylko korepetytor może zadać notatkę jako pracę domową', async () => {
  profile.value = { is_tutor: false } as Profile
  expect((await show()).text()).not.toContain('Zadaj jako pracę domową')

  profile.value = { is_tutor: true } as Profile
  expect((await show()).text()).toContain('Zadaj jako pracę domową')
})
