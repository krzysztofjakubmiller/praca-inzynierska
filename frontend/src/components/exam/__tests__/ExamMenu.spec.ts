import { beforeAll, beforeEach, describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'

import ExamMenu from '@/components/exam/ExamMenu.vue'
import { markSeen } from '@/news'
import { profile, type Profile } from '@/profile'
import router from '@/router'

beforeAll(() => {
  // Router przewija stronę po każdej zmianie adresu, a jsdom nie umie przewijać.
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
})

function tickets(...exams: Profile['exams']) {
  profile.value = { exams } as Profile
}

beforeEach(() => tickets('matura-podstawowa', 'matura-rozszerzona'))

async function render(lastStation?: string) {
  await router.push('/matura-podstawowa')
  return mount(ExamMenu, { props: { lastStation }, global: { plugins: [router] } })
}

describe('ExamMenu', () => {
  it('groups everything outside the map', async () => {
    const menu = await render()
    expect(menu.findAll('h2').map((heading) => heading.text())).toEqual([
      'Dziś',
      'Ćwiczenia',
      'Arkusze',
      'Postęp',
      'Materiały',
      'Egzaminy',
      'Konto',
    ])
  })

  it('marks the exam the student is on now', async () => {
    const current = (await render()).find('[aria-current="page"]')
    expect(current.text()).toBe('Matura podstawowa')
    expect(current.attributes('href')).toBe('/matura-podstawowa')
  })

  it('switches only between the exams of the account', async () => {
    const maps = async () =>
      (await render())
        .findAll('a')
        .map((link) => link.text())
        .filter((text) => /^(Matura|Egzamin)/.test(text))
    expect(await maps()).toEqual(['Matura podstawowa', 'Matura rozszerzona'])

    tickets('matura-podstawowa')
    expect(await maps()).toEqual([])
  })

  it('opens the sheet analysis of the current exam and never of an exam without a ticket', async () => {
    const link = (await render()).findAll('a').find((item) => item.text() === 'Analiza arkuszy')!
    expect(link.attributes('href')).toBe('/analiza/matura-podstawowa')

    await router.push('/analiza/e8')
    expect(router.currentRoute.value.path).toBe('/analiza/matura-rozszerzona')
  })

  it('shows homework only to a student with a tutor', async () => {
    const homework = async () =>
      (await render()).findAll('a').find((item) => item.text() === 'Praca domowa')
    expect(await homework()).toBeUndefined()

    profile.value = { exams: ['matura-podstawowa'], has_tutor: true } as Profile
    expect((await homework())?.attributes('href')).toBe('/matura-podstawowa/praca-domowa')
  })

  it('marks homework the student has not seen yet', async () => {
    const marked = async () =>
      (await render())
        .findAll('a')
        .find((item) => item.text() === 'Praca domowa')!
        .find('[aria-label="nowość"]')
        .exists()
    const student = { exams: ['matura-podstawowa'], has_tutor: true } as Profile

    profile.value = { ...student, new_homework: true }
    expect(await marked()).toBe(true)
    profile.value = { ...student, new_homework: false }
    expect(await marked()).toBe(false)
  })

  it('shows the panel only to an administrator', async () => {
    expect((await render()).text()).not.toContain('Administrator')

    profile.value = { exams: ['matura-podstawowa'], is_admin: true } as Profile
    const link = (await render()).findAll('a').find((item) => item.text() === 'Panel')
    expect(link?.attributes('href')).toBe('/panel')
  })

  it('marks the diagnostic sheet as new until the student opens it', async () => {
    const menu = await render()
    const link = menu.findAll('a').find((item) => item.text() === 'Arkusz diagnostyczny')
    expect(link?.attributes('href')).toBe('/matura-podstawowa/arkusz-diagnostyczny')
    expect(menu.find('[aria-label="nowość"]').exists()).toBe(true)

    markSeen('diagnostic')
    await nextTick()
    expect(menu.find('[aria-label="nowość"]').exists()).toBe(false)
  })

  it('opens reviews and random tasks of the same exam', async () => {
    const links = (await render()).findAll('a')
    const href = (label: string) => links.find((item) => item.text() === label)?.attributes('href')
    expect(href('Powtórki')).toBe('/matura-podstawowa/powtorki')
    expect(href('Tryb losowy')).toBe('/matura-podstawowa/losowe')
  })

  it('adds the arithmetic drills only for the eighth grade exam', async () => {
    const drills = ['Działania pisemne', 'Tabliczka mnożenia']
    const links = (menu: Awaited<ReturnType<typeof render>>) =>
      menu
        .findAll('a')
        .filter((link) => drills.includes(link.text()))
        .map((link) => link.attributes('href'))
    expect(links(await render())).toEqual([])

    tickets('e8')
    await router.push('/e8')
    const menu = mount(ExamMenu, { global: { plugins: [router] } })
    expect(links(menu)).toEqual(['/e8/dzialania-pisemne', '/e8/tabliczka-mnozenia'])
  })

  it('continues the last topic, and only when there is one', async () => {
    expect((await render()).text()).not.toContain('Kontynuuj')
    const link = (await render('potegi')).findAll('a').find((item) => item.text() === 'Kontynuuj')
    expect(link?.attributes('href')).toBe('/matura-podstawowa/cwicz/potegi')
  })

  it('logs out and leaves for the login page', async () => {
    const menu = await render()
    const fetch = vi
      .fn<typeof globalThis.fetch>()
      .mockResolvedValue(new Response(null, { status: 204 }))
    vi.stubGlobal('fetch', fetch)
    const button = menu.findAll('button').find((item) => item.text() === 'Wyloguj')
    await button?.trigger('click')
    expect(fetch).toHaveBeenCalledWith('/api/account/logout', expect.anything())
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('login'), 10_000)
    vi.unstubAllGlobals()
  })

  it('tells the drawer to close after a choice', async () => {
    const menu = await render()
    await menu.find('a').trigger('click')
    expect(menu.emitted('navigate')).toHaveLength(1)
  })
})
