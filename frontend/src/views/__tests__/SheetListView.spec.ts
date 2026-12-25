import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import SheetListView from '../SheetListView.vue'
import { addVariant, listCheckSheets, listSheets, loadProgress, removeVariant, renameVariant, saveProgress, startProgress } from '@/sheets'

vi.mock('@/sheets', async (original) => {
  const sheets = await original<typeof import('@/sheets')>()
  return {
    ...sheets,
    listSheets: vi.fn<typeof sheets.listSheets>(),
    listCheckSheets: vi.fn<typeof sheets.listCheckSheets>(),
    addVariant: vi.fn<typeof sheets.addVariant>(),
    removeVariant: vi.fn<typeof sheets.removeVariant>(),
    renameVariant: vi.fn<typeof sheets.renameVariant>(),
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
  variant_number: null,
  variant_name: null,
  variant_of: null,
  variant_tasks: 12,
  last: null,
}
const variant = { ...original, key: 'wariant-7', variant_number: 1, variant_of: original.key }

async function open(check = false) {
  const page = { template: '<div />' }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: page },
      { path: '/:exam', component: page },
      { path: '/:exam/arkusze', name: 'sheets', component: page },
      { path: '/:exam/arkusze-sprawdzajace', name: 'check-sheets', component: page },
      { path: '/:exam/arkusze-rozwiazane', name: 'solved-sheets', component: page },
      { path: '/:exam/arkusz/:sheetKey', name: 'sheet', component: page },
      { path: '/:exam/arkusz/:sheetKey/druk', name: 'sheet-print', component: page },
    ],
  })
  const view = mount(SheetListView, { props: { exam: EXAM, check }, global: { plugins: [router] } })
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

it('daje warianty także przy arkuszach sprawdzających', async () => {
  const sheet = { ...original, key: 'zestaw-2-dom', title: 'Maj + grudzień 2026' }
  vi.mocked(listCheckSheets).mockResolvedValue([
    sheet,
    { ...sheet, key: 'wariant-9', variant_number: 1, variant_of: sheet.key },
  ])
  vi.mocked(addVariant).mockResolvedValue({ key: 'wariant-10' })
  const { view, router, click } = await open(true)

  expect(view.get('h3').text()).toBe('Maj + grudzień 2026, wariant 1')
  await click('Rozwiąż wariant')

  expect(addVariant).toHaveBeenCalledWith(EXAM, sheet.key)
  expect(router.currentRoute.value.params.sheetKey).toBe('wariant-10')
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

it('trzyma warianty w rozwijanej liście pod ich arkuszem', async () => {
  const other = { ...original, key: 'maj-2024-5-2023', source: 'Maj', month: 5 }
  vi.mocked(listSheets).mockResolvedValue([original, variant, other])
  const { view } = await open()

  const cards = view.findAll('.sheets__item')
  expect(cards).toHaveLength(2)
  expect(cards[0]!.get('details').text()).toContain('Moje warianty (1)')
  expect(cards[1]!.find('details').exists()).toBe(false)
})

it('zmienia nazwę wariantu, a pusta przywraca domyślną', async () => {
  vi.mocked(listSheets).mockResolvedValue([original, { ...variant }])
  const { view, click } = await open()

  await click('Zmień nazwę')
  await view.get('details input').setValue(' Próba z tatą ')
  await view.get('details form').trigger('submit')
  await flushPromises()
  expect(renameVariant).toHaveBeenCalledWith(EXAM, variant.key, ' Próba z tatą ')
  expect(view.get('details h3').text()).toBe('Próba z tatą')

  await click('Zmień nazwę')
  await view.get('details input').setValue('')
  await view.get('details form').trigger('submit')
  await flushPromises()
  expect(view.get('details h3').text()).toBe('Sierpień 2024, wariant 1')
})

it('spóźniona lista poprzedniego egzaminu nie zastępuje nowej', async () => {
  let answerFirst!: (sheets: (typeof original)[]) => void
  vi.mocked(listSheets)
    .mockReset()
    .mockReturnValueOnce(new Promise((resolve) => (answerFirst = resolve)))
    .mockResolvedValueOnce([{ ...original, year: 2025 }])
  const { view } = await open()

  await view.setProps({ exam: 'e8' })
  await flushPromises()
  answerFirst([{ ...original, year: 2019 }])
  await flushPromises()

  expect(view.text()).toContain('2025')
  expect(view.text()).not.toContain('2019')
})
