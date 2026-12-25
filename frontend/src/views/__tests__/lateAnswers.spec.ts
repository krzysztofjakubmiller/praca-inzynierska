import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import AnalysisView from '../AnalysisView.vue'
import NotesView from '../NotesView.vue'
import TheoryView from '../TheoryView.vue'

vi.mock('vue-router', () => ({ useRouter: () => ({}) }))

// Pierwsza strona dostaje odpowiedź dopiero po tym, jak uczeń otworzył drugą.
function slowFor(part: string, answer: (url: string) => object) {
  let release = () => {}
  const slow = new Promise<void>((resolve) => (release = resolve))
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string) => {
      if (url.endsWith(part)) await slow
      return new Response(JSON.stringify(answer(url)))
    }),
  )
  return async () => {
    release()
    await flushPromises()
  }
}

const global = {
  stubs: { RouterLink: RouterLinkStub, TaskTypes: true, TopicChanges: true, TopicMap: true },
}

afterEach(() => vi.unstubAllGlobals())

it('analiza arkuszy zostaje przy egzaminie wybranym jako ostatni', async () => {
  const finish = slowFor('/e8', (url) => ({
    topics: [{ id: 1, code: 'x', name: url.endsWith('/e8') ? 'Temat E8' : 'Temat matury' }],
    kinds: [{ code: 'maj', name: 'Maj' }],
    tasks: [
      {
        id: 1,
        topic_id: 1,
        kind: 'maj',
        year: 2026,
        month: 5,
        number: 1,
        points: 1,
        checked: true,
      },
    ],
    params: { full_points: 30, full_weight_from: 0, older_weight: 0.5 },
  }))
  const wrapper = mount(AnalysisView, { props: { exam: 'e8' }, global })
  await wrapper.setProps({ exam: 'matura-podstawowa' })
  await flushPromises()
  await finish()

  expect(wrapper.get('.ranking').text()).toContain('Temat matury')
})

it('lista notatek zostaje przy egzaminie wybranym jako ostatni', async () => {
  const finish = slowFor('/e8', (url) => [
    {
      topic: 'fundamenty',
      notes: [
        {
          slug: 'a',
          title: url.endsWith('/e8') ? 'Notatka E8' : 'Notatka matury',
          open: true,
          exercises: 1,
          done: 0,
        },
      ],
    },
  ])
  const wrapper = mount(NotesView, { props: { exam: 'e8' }, global })
  await wrapper.setProps({ exam: 'matura-podstawowa' })
  await flushPromises()
  await finish()

  expect(wrapper.text()).toContain('Notatka matury')
  expect(wrapper.text()).not.toContain('Notatka E8')
})

it('notatka otwarta jako ostatnia zostaje na ekranie', async () => {
  const finish = slowFor('/pierwsza', (url) => {
    const slug = url.split('/').pop()!
    if (slug === 'logarytmy') return [{ slug: 'pierwsza' }, { slug: 'druga' }]
    return {
      title: `Notatka ${slug}`,
      lead: '',
      position: 1,
      count: 2,
      next: null,
      sections: [],
      exercises: [],
      practice: [],
    }
  })
  const props = { exam: 'matura-podstawowa', topic: 'logarytmy', note: 'pierwsza' }
  const wrapper = mount(TheoryView, { props, global })
  await flushPromises()
  await wrapper.setProps({ note: 'druga' })
  await flushPromises()
  await finish()

  expect(wrapper.get('h1').text()).toBe('Notatka druga')
})
