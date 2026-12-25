import { flushPromises, mount } from '@vue/test-utils'
import { expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import SolvedSheetsView from '../SolvedSheetsView.vue'
import { listSolvedSheets, type SolvedSheet } from '@/sheets'

vi.mock('@/sheets', async (original) => ({
  ...(await original<typeof import('@/sheets')>()),
  listSolvedSheets: vi.fn<typeof listSolvedSheets>(),
}))

const solved: SolvedSheet = {
  id: 6,
  source: 'Maj',
  year: 2026,
  month: 5,
  formula: 2023,
  variant_number: null,
  variant_name: null,
  points: 30,
  max_points: 50,
  finished_at: '2026-12-20T12:00:00Z',
  used_seconds: 9000,
}

async function open(sheets: SolvedSheet[]) {
  vi.mocked(listSolvedSheets).mockResolvedValue(sheets)
  const page = { template: '<div />' }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/:exam', component: page },
      { path: '/:exam/arkusze', name: 'sheets', component: page },
      { path: '/:exam/arkusze-sprawdzajace', name: 'check-sheets', component: page },
      { path: '/:exam/arkusze-rozwiazane', name: 'solved-sheets', component: page },
      { path: '/:exam/arkusze-rozwiazane/statystyki', name: 'sheet-stats', component: page },
      { path: '/:exam/arkusz/wynik/:id', name: 'sheet-result', component: page },
    ],
  })
  await router.push('/matura-rozszerzona/arkusze-rozwiazane')
  const view = mount(SolvedSheetsView, {
    props: { exam: 'matura-rozszerzona' },
    global: { plugins: [router] },
  })
  await flushPromises()
  return view
}

it('prowadzi z listy do podsumowania każdego podejścia', async () => {
  const view = await open([solved, { ...solved, id: 4, variant_number: 0, points: 20 }])
  const links = view.findAll('.solved__sheet')

  expect(links.map((link) => link.attributes('href'))).toEqual([
    '/matura-rozszerzona/arkusz/wynik/6',
    '/matura-rozszerzona/arkusz/wynik/4',
  ])
  expect(view.get('.solved__stats').attributes('href')).toBe(
    '/matura-rozszerzona/arkusze-rozwiazane/statystyki',
  )
  expect(links[0]!.text()).toContain('60%')
  expect(links[1]!.text()).toContain('Maj 2026, usunięty wariant')
})

it('bez oddanych arkuszy mówi, co się tu pojawi', async () => {
  const view = await open([])

  expect(view.text()).toContain('Nie masz jeszcze oddanych arkuszy')
  expect(view.get('.tabs__tab--active').text()).toBe('Rozwiązane')
})
