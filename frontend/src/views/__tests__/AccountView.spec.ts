import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import App from '@/App.vue'
import { lastExam } from '@/lastExam'
import { profile } from '@/profile'
import router from '@/router'
import { stubBrowser } from './browserStubs'

type Answers = Record<string, [status: number, body?: unknown]>

const ACCOUNT = { email: 'ola@example.com', has_password: true }
const BOTH = ['matura-podstawowa', 'matura-rozszerzona']
const PROFILE = {
  exams: ['matura-podstawowa'],
  exam_year: 2027,
  target_percent: null,
  theme: 'light',
  dark_shade: 'grey',
  daily_reviews: 'srednio',
  learning_difficulties: 'brak',
  exam_years: [2027, 2028, 2029],
  exam_dates: { 'matura-podstawowa': '2027-05-05', 'matura-rozszerzona': '2027-05-11' },
  daily_review_limit: 20,
}

// Konto, na którym nie ma jeszcze żadnego rozwiązania.
const NO_TASKS: Answers = {
  '/api/profile/stats/matura-podstawowa': [200, { recent_score: null }],
  '/api/practice/progress/matura-podstawowa': [200, { topics: {}, last_station: null }],
  '/api/sheets/matura-podstawowa/rozwiazane': [200, []],
}

let wrapper: VueWrapper | undefined

// Odpowiedzi backendu według adresu; zapisany profil wraca z tym, co przyszło w zapytaniu.
function backend(answers: Answers) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      if (url === '/api/profile' && init?.method === 'PUT') {
        return new Response(JSON.stringify({ ...PROFILE, ...JSON.parse(String(init.body)) }))
      }
      const [status, body] = answers[url] ?? [500]
      return new Response(body === undefined ? null : JSON.stringify(body), { status })
    }),
  )
}

beforeAll(() => {
  // jsdom nie przewija stron, a router przewija po każdej zmianie strony.
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
})

// jsdom nie mierzy elementów i nie zna zapytań o media, a korzysta z nich konto i bryła
// na stronie logowania, na którą trafia niezalogowany.
beforeEach(stubBrowser)

afterEach(() => {
  wrapper?.unmount()
  profile.value = null
  lastExam.value = null
  localStorage.removeItem('ostatni-egzamin')
  vi.unstubAllGlobals()
})

async function renderAt(path: string) {
  await router.push(path)
  // jsdom nie wczytuje czcionek, na które czeka mapa po odebraniu biletu.
  wrapper = mount(App, { global: { plugins: [router], stubs: { MetroMap: true } } })
  await flushPromises()
  return wrapper
}

function button(page: VueWrapper, text: string) {
  return page.findAll('button').find((item) => item.text() === text)!
}

describe('account page', () => {
  it('sends a visitor without a session to the login page', async () => {
    backend({ '/api/account': [401, { detail: ['Nie zalogowano.'] }] })

    await renderAt('/konto')

    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('login'))
  })

  it('logs out', async () => {
    backend({
      '/api/account': [200, ACCOUNT],
      '/api/profile': [200, PROFILE],
      '/api/account/logout': [204],
    })
    const page = await renderAt('/konto')
    await vi.waitFor(() => expect(page.text()).toContain('Zalogowano jako'))

    await button(page, 'Wyloguj').trigger('click')

    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('login'))
    expect(fetch).toHaveBeenCalledWith('/api/account/logout', expect.anything())
  })

  it('offers a retry when the server does not answer', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    const page = await renderAt('/konto')
    expect(page.text()).toContain('Serwer nie odpowiada')

    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE], ...NO_TASKS })
    await button(page, 'Spróbuj ponownie').trigger('click')
    await flushPromises()

    expect(page.text()).not.toContain('Serwer nie odpowiada')
    expect(page.text()).toContain('Zalogowano jako ola@example.com')
  })

  it('saves „Byle zdać” and shows it only with the basic matura', async () => {
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE] })
    const page = await renderAt('/konto/ustawienia')
    const row = () => page.findAll('label').find((item) => item.text() === 'Byle zdać')

    await row()!.find('input').trigger('change')
    await flushPromises()
    expect(profile.value?.just_pass).toBe(true)

    profile.value = { ...profile.value!, exams: ['matura-rozszerzona'] }
    await flushPromises()
    expect(row()).toBeUndefined()
  })

  it('shows the account even when the profile does not load', async () => {
    backend({ '/api/account': [200, ACCOUNT] })

    const page = await renderAt('/konto')

    expect(page.text()).toContain('Zalogowano jako ola@example.com')
    expect(page.text()).toContain('Nie udało się wczytać ustawień.')
  })

  it('counts the days to the matura from the profile', async () => {
    vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-10-16T12:00:00') })
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE] })

    const page = await renderAt('/konto')
    vi.useRealTimers()

    expect(page.find('h1').text().replace(/\s+/g, ' ')).toBe('201 dni do matury')
  })

  it('offers the example progress before the first tasks', async () => {
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE], ...NO_TASKS })

    const page = await renderAt('/konto')

    const link = page.findAll('a').find((item) => item.text() === 'Zobacz przykładowy postęp')
    expect(link?.attributes('href')).toBe('/demo/postep/matura-podstawowa')
  })

  it('has tabs for the profile, settings, progress and tickets', async () => {
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE] })

    const page = await renderAt('/konto/ustawienia')

    const tabs = page.findAll('nav[aria-label="Konto"] a')
    expect(tabs.map((tab) => tab.text())).toEqual(['Profil', 'Ustawienia', 'Postęp', 'Bilety'])
    expect(page.find('[aria-current="page"]').text()).toBe('Ustawienia')
  })

  it.each([
    [['matura-podstawowa'], 'Matura podstawowa, 5 maja 2027'],
    [BOTH, 'Matura rozszerzona, 11 maja 2027'],
  ])('takes the exam of the account from the tickets %j', async (exams, text) => {
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, { ...PROFILE, exams }] })
    const page = await renderAt('/konto/ustawienia')

    expect(page.find('.station').text()).toContain(text)
  })
})

describe('last used exam', () => {
  it('shows the account in the colours of the last opened map and goes back to it', async () => {
    backend({
      '/api/account': [200, ACCOUNT],
      '/api/profile': [200, { ...PROFILE, exams: BOTH }],
    })
    await router.push('/matura-podstawowa')

    const page = await renderAt('/konto')

    expect(page.find('.station').attributes('style')).toContain('--exam-matura-podstawowa')
    expect(page.find('.station').text()).toContain('Matura podstawowa, 5 maja 2027')
    expect(page.find('.station__back').attributes('href')).toBe('/matura-podstawowa')
  })

  it('forgets a map without a ticket', async () => {
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE] })
    await router.push('/e8')

    const page = await renderAt('/konto')

    expect(page.find('.station__back').attributes('href')).toBe('/matura-podstawowa')
  })
})

describe('tickets', () => {
  it('shows a free ticket for every exam of the account', async () => {
    backend({
      '/api/account': [200, ACCOUNT],
      '/api/profile': [200, { ...PROFILE, exams: BOTH }],
    })
    const page = await renderAt('/konto/platnosci')

    expect(page.findAll('.ticket h2').map((name) => name.text())).toEqual([
      'Matura podstawowa',
      'Matura rozszerzona',
    ])
    expect(page.find('.ticket').text()).toContain('bezpłatnie')
    expect(page.text()).not.toContain('zł')
  })

  it('lets both maturas go together and blocks the eighth grade exam', async () => {
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE] })
    const page = await renderAt('/platnosc')
    const option = (id: string) => page.find<HTMLInputElement>(`input[value="${id}"]`)
    await vi.waitFor(() => expect(option('matura-podstawowa').element.checked).toBe(true))
    expect(option('e8').element.disabled).toBe(true)

    await option('matura-rozszerzona').setValue(true)
    await page.find('form').trigger('submit')
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('extended-matura'))

    expect(fetch).toHaveBeenCalledWith(
      '/api/profile',
      expect.objectContaining({
        method: 'PUT',
        body: expect.stringContaining('"exams":["matura-podstawowa","matura-rozszerzona"]'),
      }),
    )
  })

  it('replaces the matura with the eighth grade exam chosen on the landing page', async () => {
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE] })
    const page = await renderAt('/platnosc?egzamin=e8')
    const option = (id: string) => page.find<HTMLInputElement>(`input[value="${id}"]`)

    await vi.waitFor(() => expect(option('e8').element.checked).toBe(true))
    expect(option('matura-podstawowa').element.checked).toBe(false)
    expect(option('matura-podstawowa').element.disabled).toBe(true)
  })
})

describe('settings', () => {
  it('saves the number of reviews from the tiles', async () => {
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE] })
    const page = await renderAt('/konto/ustawienia')

    await page.find('input[value="duzo"]').setValue(true)
    await flushPromises()

    expect(fetch).toHaveBeenCalledWith(
      '/api/profile',
      expect.objectContaining({ method: 'PUT', body: expect.stringContaining('"duzo"') }),
    )
  })

  it('shows the dark background choice only with the dark theme', async () => {
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE] })
    const page = await renderAt('/konto/ustawienia')
    expect(page.text()).not.toContain('Tło ciemnego motywu')

    await page.find('input[value="dark"]').setValue(true)
    await flushPromises()

    expect(page.text()).toContain('Tło ciemnego motywu')
  })
})

describe('progress page', () => {
  it('links to the other exam only with tickets for both', async () => {
    backend({ '/api/account': [200, ACCOUNT], '/api/profile': [200, PROFILE] })
    const basic = await renderAt('/konto/postep/matura-podstawowa')
    expect(basic.text()).not.toContain('Matura rozszerzona')
    basic.unmount()

    backend({
      '/api/account': [200, ACCOUNT],
      '/api/profile': [200, { ...PROFILE, exams: BOTH }],
    })
    const extended = await renderAt('/konto/postep/matura-rozszerzona')
    const other = extended.findAll('a').find((item) => item.text() === 'Matura podstawowa')
    expect(other?.attributes('href')).toBe('/konto/postep/matura-podstawowa')
  })
})

describe('example progress', () => {
  it('works without an account and says the data is made up', async () => {
    backend({})

    const page = await renderAt('/demo/postep/matura-podstawowa')

    expect(page.text()).toContain('Przykładowe dane')
    expect(page.findAll('h3').map((heading) => heading.text())).toContain('Trasa do matury')
    const join = page.findAll('a').filter((item) => item.text() === 'Załóż konto')
    expect(join[0]?.attributes('href')).toBe('/rejestracja')
  })
})
