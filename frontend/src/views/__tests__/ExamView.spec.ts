import { afterEach, beforeAll, describe, it, expect, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { defineComponent, h } from 'vue'

import { setMapView } from '@/composables/useMapView'
import { saveDiagnostic } from '@/diagnostic'
import { BASIC_MAP, EXTENDED_MAP } from '@/maps'
import { BASIC_DEMO_PROGRESS } from '@/maps/basic/demoProgress'
import { EXTENDED_DEMO_PROGRESS } from '@/maps/extended/demoProgress'
import type { MapProgress, TopicMap } from '@/maps/types'
import { profile, type Profile } from '@/profile'
import router from '@/router'
import ExamView from '@/views/ExamView.vue'

// jsdom nie rysuje, więc mapę zastępuje atrapa, która zgłasza wybór stacji i pokazuje treść nad mapą.
const MapStub = defineComponent({
  name: 'MetroMap',
  emits: ['select'],
  setup(_, { expose, slots }) {
    expose({ focusStation: () => {} })
    return () => h('div', slots.before?.())
  },
})

let wrapper: VueWrapper | undefined

beforeAll(() => {
  // Router przewija stronę po każdej zmianie adresu, a lista po wyborze karty; jsdom nie umie przewijać.
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
  Element.prototype.scrollBy = () => {}
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  )
  // jsdom ma element dialog, ale bez otwierania i zamykania.
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
    this.dispatchEvent(new Event('close'))
  }
})

afterEach(() => {
  wrapper?.unmount()
  setMapView('map')
  localStorage.clear()
  progressReply = NOT_LOGGED_IN
  examDates = {} as Profile['exam_dates']
  justPass = false
  vi.useRealTimers()
})

interface ExamProps {
  map: TopicMap
  progress: MapProgress<string>
}

const BASIC: ExamProps = {
  map: BASIC_MAP,
  progress: BASIC_DEMO_PROGRESS,
}
const EXTENDED: ExamProps = {
  map: EXTENDED_MAP,
  progress: EXTENDED_DEMO_PROGRESS,
}

// Domyślnie nikt nie jest zalogowany, więc mapa pokazuje przykładowy postęp.
const NOT_LOGGED_IN = { status: 401, body: { detail: ['Nie zalogowano.'] } as object }
let progressReply = NOT_LOGGED_IN
let examDates = {} as Profile['exam_dates']
let justPass = false

async function render(desktop: boolean, props = BASIC) {
  const { status, body } = progressReply
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify(body), { status })),
  )
  vi.stubGlobal('matchMedia', () => ({
    matches: desktop,
    addEventListener() {},
    removeEventListener() {},
  }))
  // Router wpuszcza na strony egzaminu tylko zalogowanego ucznia z biletem.
  profile.value = {
    exams: ['matura-podstawowa'],
    exam_dates: examDates,
    just_pass: justPass,
  } as Profile
  await router.push('/matura-podstawowa')
  wrapper = mount(ExamView, {
    props,
    global: { plugins: [router], stubs: { MetroMap: MapStub } },
    attachTo: document.body,
  })
  return wrapper
}

const side = (page: VueWrapper) => page.find('.exam-side')
const button = (page: VueWrapper, label: string) => page.find(`button[aria-label="${label}"]`)
const legendButton = (page: VueWrapper) =>
  page.findAll('button').find((item) => item.text() === 'Legenda')!
const pickStation = (page: VueWrapper, id: string) =>
  page.findComponent(MapStub).vm.$emit('select', id)

describe('ExamView on a computer', () => {
  it('keeps the menu in the left column', async () => {
    const page = await render(true)
    expect(side(page).find('nav').exists()).toBe(true)
    expect(button(page, 'Menu').exists()).toBe(false)
  })

  it('puts the chosen topic in place of the menu and brings the menu back', async () => {
    const page = await render(true)
    await pickStation(page, 'wielomiany')
    expect(side(page).find('h2').text()).toBe('Wielomiany')
    expect(side(page).find('nav').exists()).toBe(false)
    await button(page, 'Zamknij').trigger('click')
    expect(side(page).find('nav').exists()).toBe(true)
  })

  it('folds the menu into a bar and unfolds it', async () => {
    const page = await render(true)
    await button(page, 'Zwiń menu').trigger('click')
    expect(side(page).classes()).toContain('exam-side--collapsed')
    expect(side(page).find('nav').exists()).toBe(false)
    await button(page, 'Rozwiń menu').trigger('click')
    expect(side(page).find('nav').exists()).toBe(true)
  })

  it('unfolds the menu with the chosen topic and leaves it open after closing', async () => {
    const page = await render(true)
    await button(page, 'Zwiń menu').trigger('click')
    await pickStation(page, 'logarytmy')
    expect(side(page).classes()).not.toContain('exam-side--collapsed')
    expect(side(page).find('h2').text()).toBe('Logarytmy')
    await button(page, 'Zamknij').trigger('click')
    expect(side(page).find('nav').exists()).toBe(true)
  })

  it('shows the legend in place of the menu, also from a folded menu', async () => {
    const page = await render(true)
    await button(page, 'Zwiń menu').trigger('click')
    await legendButton(page).trigger('click')
    expect(side(page).classes()).not.toContain('exam-side--collapsed')
    expect(side(page).find('h2').text()).toBe('Legenda')
    await button(page, 'Zamknij legendę').trigger('click')
    expect(side(page).find('nav').exists()).toBe(true)
  })
})

describe('ExamView list', () => {
  it('swaps the map for the list and opens topics from it', async () => {
    const page = await render(true)
    const views = page.find('[aria-label="Widok tematów"]').findAll('button')
    await views[1]!.trigger('click')
    expect(views[1]!.attributes('aria-pressed')).toBe('true')
    expect(page.findComponent(MapStub).exists()).toBe(false)
    const wielomiany = page
      .findAll('.topic-card h3 button')
      .find((button) => button.text() === 'Wielomiany')!
    await wielomiany.trigger('click')
    expect(side(page).find('h2').text()).toBe('Wielomiany')
  })
})

describe('ExamView next step', () => {
  it('starts the column with the next step on a computer', async () => {
    const page = await render(true)
    expect(side(page).find('.next-step').text()).toBe('Powtórki · 78')
  })

  it('floats the next step over the map on a phone and hides it under the topic', async () => {
    const page = await render(false)
    expect(page.find('.exam-page__next').text()).toBe('Powtórki · 78')
    await pickStation(page, 'wielomiany')
    expect(page.find('.exam-page__next').exists()).toBe(false)
  })
})

describe('ExamView on a phone', () => {
  it('opens the legend above the map', async () => {
    const page = await render(false)
    const legend = legendButton(page)
    await legend.trigger('click')
    expect(legend.attributes('aria-expanded')).toBe('true')
    expect(page.findComponent(MapStub).find('h2').text()).toBe('Legenda')
  })

  it('keeps the menu in a drawer that opens from the header', async () => {
    const page = await render(false)
    expect(side(page).exists()).toBe(false)
    const drawer = page.find('dialog')
    expect(drawer.attributes('open')).toBeUndefined()
    await button(page, 'Menu').trigger('click')
    expect(drawer.attributes('open')).toBeDefined()
    await button(page, 'Zamknij menu').trigger('click')
    expect(drawer.attributes('open')).toBeUndefined()
  })
})

describe('ExamView for the extended matura', () => {
  it('shows its own exam, lines and topics', async () => {
    const page = await render(true, EXTENDED)
    expect(page.find('h1').text()).toBe('Matura rozszerzona')
    await pickStation(page, 'pochodna')
    expect(side(page).find('h2').text()).toBe('Pochodna')
    expect(side(page).text()).toContain('Linia Analizy matematycznej')
  })

  it('drops the chosen topic when the menu switches to another exam', async () => {
    const page = await render(true)
    await pickStation(page, 'wielomiany')
    await page.setProps(EXTENDED)
    expect(side(page).find('nav').exists()).toBe(true)
  })
})

describe('ExamView for a logged-in student', () => {
  it('shows the progress from the server instead of the example', async () => {
    progressReply = {
      status: 200,
      body: {
        topics: {
          potegi: { total: 4, points: 20, done: 1, due: 0, recent: { attempts: 1, correct: 1 } },
          algebra: { total: 4, points: 30, done: 0, due: 0, recent: { attempts: 0, correct: 0 } },
        },
        last_station: 'potegi',
      },
    }
    const page = await render(true)
    await flushPromises()
    setMapView('list')
    await flushPromises()

    expect(page.text()).toContain('25%')
    expect(page.find('[role="progressbar"]').attributes('aria-valuenow')).toBe('10')
    expect(page.text()).not.toContain('Kontynuuj · Wielomiany')
    expect(page.find('.next-step').text()).toBe('Kontynuuj · Potęgi')
  })

  it('sends a new student to the diagnostic sheet, and after it to the first topic', async () => {
    progressReply = { status: 200, body: { topics: {}, last_station: null } }
    const page = await render(true)
    await flushPromises()
    expect(page.find('.next-step').text()).toBe('Arkusz diagnostyczny')

    page.unmount()
    saveDiagnostic('matura-podstawowa', { answers: [], finished: true })
    const later = await render(true)
    await flushPromises()
    expect(later.find('.next-step').text()).toBe('Zacznij · Logarytmy')
  })
})

describe('ExamView study plan', () => {
  const months = (page: VueWrapper) => page.findAll('.month-bar button')
  const planned = (page: VueWrapper) =>
    page.findComponent({ name: 'TopicList' }).props('planned') as string[]

  async function renderPlan() {
    vi.useFakeTimers({ toFake: ['Date'], now: new Date(2027, 0, 1) })
    examDates = { 'matura-podstawowa': '2027-05-05' } as Profile['exam_dates']
    const topic = { total: 4, points: 10, done: 0, due: 0, recent: { attempts: 0, correct: 0 } }
    progressReply = {
      status: 200,
      body: {
        topics: Object.fromEntries(BASIC_MAP.graph.studyOrder.map((id) => [id, topic])),
        last_station: null,
      },
    }
    saveDiagnostic('matura-podstawowa', { answers: [], finished: true })
    setMapView('list')
    const page = await render(true)
    await flushPromises()
    return page
  }

  it('marks the stations of the first month and of the one chosen later', async () => {
    const page = await renderPlan()
    expect(months(page).map((month) => month.attributes('aria-label'))).toEqual([
      'styczeń 2027, 7 stacji',
      'luty 2027, 8 stacji',
      'marzec 2027, 7 stacji',
      'kwiecień 2027, powtórki',
      'maj 2027, powtórki',
    ])
    expect(planned(page)[0]).toBe('procenty')
    expect(page.findAll('.topic-card__number')).toHaveLength(7)
    expect(page.find('.next-step').text()).toBe('Zacznij · Procenty')

    await months(page)[1]!.trigger('click')
    expect(months(page)[1]!.attributes('aria-pressed')).toBe('true')
    expect(planned(page)).toHaveLength(8)
    expect(planned(page)).not.toContain('procenty')
  })

  it('shows the whole map after clicking the chosen month again', async () => {
    const page = await renderPlan()
    await months(page)[0]!.trigger('click')
    expect(planned(page)).toEqual([])
    expect(page.find('.topic-list__stop--faded').exists()).toBe(false)
  })

  it('marks all the easiest stations at once with „Byle zdać”', async () => {
    justPass = true
    const page = await renderPlan()
    expect(planned(page)).toEqual(BASIC_MAP.graph.easyOrder)
    expect(page.find('.month-bar').text()).toContain('Byle zdać: najpierw najłatwiejsze tematy')
    expect(page.find('.next-step').text()).toBe('Zacznij · Wykresy')

    await months(page)[0]!.trigger('click')
    expect(planned(page).length).toBeLessThan(BASIC_MAP.graph.easyOrder!.length)
    await months(page)[0]!.trigger('click')
    expect(planned(page)).toEqual(BASIC_MAP.graph.easyOrder)
  })
})

it('spóźniony postęp poprzedniego egzaminu nie trafia na nową mapę', async () => {
  const page = await render(true)
  let answerFirst!: (response: Response) => void
  const reply = (lastStation: string) =>
    new Response(JSON.stringify({ topics: {}, last_station: lastStation }))
  const fetch = vi
    .fn<typeof globalThis.fetch>()
    .mockReturnValueOnce(new Promise((resolve) => (answerFirst = resolve)))
    .mockResolvedValueOnce(reply('logarytmy'))
  vi.stubGlobal('fetch', fetch)

  await page.setProps(EXTENDED)
  await page.setProps(BASIC)
  await flushPromises()
  answerFirst(reply('wielomiany'))
  await flushPromises()

  expect(fetch).toHaveBeenCalledTimes(2)
  expect(page.findComponent({ name: 'ExamMenu' }).props('lastStation')).toBe('logarytmy')
})
