import { beforeAll, describe, it, expect, vi } from 'vitest'

import { mount, flushPromises } from '@vue/test-utils'
import App from '../App.vue'
import router from '@/router'
import { PRODUCT_NAME } from '@/config/product'
import { lastExam } from '@/lastExam'
import { profile, type Profile } from '@/profile'

beforeAll(() => {
  // jsdom nie obsługuje przewijania, a router przewija po każdej zmianie strony.
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
  // jsdom nie ma też obserwatorów rozmiaru i widoczności ani zapytań o media, z których
  // korzystają strona mapy i bilety na wizytówce.
  const observer = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  }
  vi.stubGlobal('ResizeObserver', observer)
  vi.stubGlobal('IntersectionObserver', observer)
  vi.stubGlobal('matchMedia', () => ({
    matches: false,
    addEventListener() {},
    removeEventListener() {},
  }))
})

async function renderAt(path: string) {
  await router.push(path)
  // jsdom nie ma WebGL ani pomiaru tekstu, więc płótno z bryłami i mapę zastępujemy atrapami.
  const wrapper = mount(App, {
    global: { plugins: [router], stubs: { SolidCanvas: true, MetroMap: true } },
  })
  await flushPromises()
  return wrapper
}

describe('App', () => {
  // Wizytówka 3.5 ma płótna i animacje, których jsdom nie wyrysuje, więc sprawdzamy sam adres.
  it.each(['/', '/wizytowka'])('shows the chosen landing page at %s', async (path) => {
    type Loader = () => Promise<{ default: unknown }>
    const page = async (address: string) =>
      (await (router.resolve(address).matched[0]!.components!.default as Loader)()).default
    expect(await page(path)).toBe(await page('/wizytowka3/a35'))
  }, 20000)

  it('shows a retry instead of an empty page when a page file does not load', async () => {
    router.addRoute({
      path: '/bez-serwera',
      component: () => Promise.reject(new TypeError('Failed to fetch dynamically imported module')),
    })
    const wrapper = mount(App, { global: { plugins: [router] } })
    await router.push('/bez-serwera').catch(() => {})
    await flushPromises()

    expect(wrapper.text()).toContain('Serwer nie odpowiada')
    expect(wrapper.find('button').text()).toBe('Spróbuj ponownie')
    wrapper.unmount()
  })

  it('shows the coming soon page at /wkrotce', async () => {
    const wrapper = await renderAt('/wkrotce')
    expect(wrapper.find('h1').text()).toBe('Wkrótce')
    expect(document.title).toBe(`Wkrótce · ${PRODUCT_NAME}`)
  })

  it('shows the basic matura page at /matura-podstawowa', async () => {
    const wrapper = await renderAt('/matura-podstawowa')
    expect(wrapper.find('h1').text()).toBe('Matura podstawowa')
    expect(document.title).toBe(`Matura podstawowa · ${PRODUCT_NAME}`)
  })

  it('asks a visitor to log in before showing the app', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 401 })))
    await router.push('/matura-podstawowa/powtorki')

    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query.dalej).toBe('/matura-podstawowa/powtorki')
  })

  it.each([
    ['/matura-podstawowa/arkusz/zestaw-5-dom/druk', 'sheet-print'],
    ['/matura-podstawowa/powtorki', 'payment'],
  ])('sends a tutor without a ticket from %s to %s', async (path, name) => {
    profile.value = { exams: [], is_tutor: true } as unknown as Profile
    await router.push(path)

    expect(router.currentRoute.value.name).toBe(name)
  })

  it.each([
    [['matura-podstawowa'], 'basic-matura'],
    [[], 'payment'],
  ])('opens the app of a student with tickets for %j', async (exams, name) => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify({ exams, exam_dates: {} }), { status: 200 })),
    )
    profile.value = null
    lastExam.value = 'matura-podstawowa'
    await router.push('/wkrotce')
    await router.push('/')

    expect(router.currentRoute.value.name).toBe(name)
  })

  it('shows the exam symbol as the tab icon on an exam page', async () => {
    document.head.innerHTML = '<link rel="icon" href="/favicon.svg">'
    const icon = document.querySelector<HTMLLinkElement>('link[rel="icon"]')!

    profile.value = {
      exams: ['matura-rozszerzona'],
      exam_dates: { 'matura-rozszerzona': '2027-05-11' },
    } as Profile
    await renderAt('/matura-rozszerzona')
    expect(icon.getAttribute('href')).toBe('/favicon-matura-rozszerzona.svg')

    await renderAt('/wkrotce')
    expect(icon.getAttribute('href')).toBe('/favicon.svg')
  })

  it('asks for the panel password before showing the panel', async () => {
    const wrapper = await renderAt('/panel')

    expect(wrapper.find('h1').text()).toBe('Panel')
    expect(router.currentRoute.value.name).toBe('panel-access')
    expect(router.currentRoute.value.query.dalej).toBe('/panel')
  })

  it('asks for the panel password before showing the archive', async () => {
    await renderAt('/archiwum')

    expect(router.currentRoute.value.name).toBe('panel-access')
    expect(router.currentRoute.value.query.dalej).toBe('/archiwum')
  })

  it('shows the not found page for an unknown path', async () => {
    const wrapper = await renderAt('/nie-istnieje')
    expect(wrapper.find('h1').text()).toBe('Nie ma takiej strony')
    expect(document.title).toBe(`Nie ma takiej strony · ${PRODUCT_NAME}`)
  })
})
