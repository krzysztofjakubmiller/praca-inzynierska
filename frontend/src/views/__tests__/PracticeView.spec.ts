import { flushPromises, mount } from '@vue/test-utils'
import { expect, it, vi } from 'vitest'
import PracticeTask from '@/components/task/PracticeTask.vue'
import router from '@/router'
import PracticeView from '../PracticeView.vue'

const filters = [
  { code: 'pola', name: 'Pola' },
  { code: 'katy', name: 'Kąty' },
]

it('po szybkiej zmianie filtrów zostaje zadanie z ostatniego wyboru', async () => {
  const waiting: ((id: number) => void)[] = []
  vi.stubGlobal('scrollTo', vi.fn<typeof window.scrollTo>())
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof fetch>(
      () =>
        new Promise((resolve) => {
          waiting.push((id) =>
            resolve(
              new Response(
                JSON.stringify({ task: { id, number_in_topic: id }, left: 5, total: 9, filters }),
              ),
            ),
          )
        }),
    ),
  )
  const view = mount(PracticeView, {
    props: { exam: 'matura-podstawowa', mode: 'cwiczenie', topic: 'logarytmy' },
    global: { plugins: [router], stubs: { PracticeTask: true } },
  })
  waiting[0]!(1)
  await flushPromises()
  const boxes = view.findAll('.practice__filter input')
  await boxes[0]!.setValue(true)
  await boxes[1]!.setValue(true)
  waiting[2]!(3)
  await flushPromises()
  waiting[1]!(2)
  await flushPromises()

  expect(view.getComponent(PracticeTask).props('task')).toMatchObject({ id: 3 })
  view.unmount()
  vi.unstubAllGlobals()
})
