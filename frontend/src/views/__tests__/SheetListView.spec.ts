import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import SheetListView from '../SheetListView.vue'
import { addVariant, listSheets, loadProgress, removeVariant, saveProgress, startProgress } from '@/sheets'

vi.mock('@/sheets', async (original) => {
  const sheets = await original<typeof import('@/sheets')>()
  return {
    ...sheets,
    listSheets: vi.fn<typeof sheets.listSheets>(),
    addVariant: vi.fn<typeof sheets.addVariant>(),
    removeVariant: vi.fn<typeof sheets.removeVariant>(),
  }
})

const EXAM = 'matura-podstawowa'
const original = {
  key: 'sierpien-2024-8-2023',
  source: 'Sierpień',
  year: 2024,
  month: 8,
  formula: 2023,
  tasks: 30,
  points: 46,
  full_points: 50,
  check: null,
  variant_number: null,
  variant_tasks: 12,
  last: null,
}
const variant = { ...original, key: 'wariant-7', variant_number: 1 }

async function open() {
  const page = { template: '<div />' }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: page },
      { path: '/:exam', component: page },
      { path: '/:exam/arkusz/:sheetKey', name: 'sheet', component: page },
      { path: '/:exam/arkusz/:sheetKey/druk', name: 'sheet-print', component: page },
    ],
  })
  const view = mount(SheetListView, { props: { exam: EXAM }, global: { plugins: [router] } })
  await flushPromises()
  const click = async (name: string) => {
    await view.findAll('button').find((item) => item.text() === name)!.trigger('click')
    await flushPromises()
  }
  return { view, router, click }
}

beforeEach(() => {
  localStorage.clear()
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
  }
  vi.mocked(listSheets).mockReset().mockResolvedValue([original, variant])
})

it('kasuje postęp dopiero po potwierdzeniu', async () => {
  saveProgress(EXAM, original.key, startProgress([], 0))
  const { view, click } = await open()

  await click('Zacznij od nowa')
  expect(view.get('dialog').text()).toContain('cały postęp w tym arkuszu zostanie utracony')
  await click('Anuluj')
  expect(loadProgress(EXAM, original.key)).not.toBeNull()

  await click('Zacznij od nowa')
  await view.get('dialog .button').trigger('click')
  expect(loadProgress(EXAM, original.key)).toBeNull()
})

it('zapisuje nowy wariant i od razu go otwiera', async () => {
  vi.mocked(addVariant).mockResolvedValue({ key: 'wariant-8' })
  const { router, click } = await open()

  await click('Rozwiąż wariant')

  expect(addVariant).toHaveBeenCalledWith(EXAM, original.key)
  expect(router.currentRoute.value.params.sheetKey).toBe('wariant-8')
})

it('usuwa wariant razem z postępem i pobiera listę z nowymi numerami', async () => {
  saveProgress(EXAM, variant.key, startProgress([], 0))
  const { view, click } = await open()
  expect(view.text()).toContain('Sierpień 2024, wariant 1')
  vi.mocked(listSheets).mockResolvedValue([original])

  await click('Usuń')
  await click('Usuń wariant')

  expect(removeVariant).toHaveBeenCalledWith(EXAM, variant.key)
  expect(loadProgress(EXAM, variant.key)).toBeNull()
  expect(view.get('ul').text()).not.toContain('wariant 1')
})

it('blokuje wariant, gdy żadne zadanie go nie ma', async () => {
  vi.mocked(listSheets).mockResolvedValue([{ ...original, variant_tasks: 0 }])
  const { view } = await open()

  const button = view.findAll('button').find((item) => item.text() === 'Rozwiąż wariant')!
  expect(button.attributes('disabled')).toBeDefined()
})
