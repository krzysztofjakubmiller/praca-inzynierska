import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { weeklyApi, type WeeklySettings } from '@/weekly'
import WeeklyMailSettings from '../WeeklyMailSettings.vue'

const SETTINGS: WeeklySettings = {
  running: true,
  enabled: true,
  weekday: 6,
  email: 'uczen@example.com',
  account_email: 'uczen@example.com',
  own_address: true,
  new_email: null,
}

async function open(settings = SETTINGS) {
  vi.spyOn(weeklyApi, 'settings').mockResolvedValue(settings)
  const page = mount(WeeklyMailSettings)
  await flushPromises()
  return page
}

afterEach(() => vi.restoreAllMocks())

describe('ustawienia cotygodniowego maila', () => {
  it('wyłącza mail i chowa resztę ustawień', async () => {
    const save = vi.spyOn(weeklyApi, 'save').mockResolvedValue({ ...SETTINGS, enabled: false })
    const page = await open()

    await page.get('input[type="checkbox"]').trigger('change')
    await flushPromises()

    expect(save).toHaveBeenCalledWith(false, 6)
    expect(page.find('select').exists()).toBe(false)
  })

  it('mówi, że wysyłka jeszcze nie ruszyła', async () => {
    const note = 'Wysyłka jeszcze nie ruszyła'

    expect((await open()).text()).not.toContain(note)
    expect((await open({ ...SETTINGS, running: false })).text()).toContain(note)
  })

  it('zmienia dzień', async () => {
    const save = vi.spyOn(weeklyApi, 'save').mockResolvedValue({ ...SETTINGS, weekday: 2 })
    const page = await open()

    await page.get('select').setValue('2')
    await flushPromises()

    expect(save).toHaveBeenCalledWith(true, 2)
    expect(page.text()).toContain('Zapisano')
  })

  it('nowy adres czeka na potwierdzenie, a mail idzie na stary', async () => {
    vi.spyOn(weeklyApi, 'changeEmail').mockResolvedValue({
      ...SETTINGS,
      new_email: 'rodzic@example.com',
    })
    const page = await open()

    await page.get('input[type="email"]').setValue('rodzic@example.com')
    await page.get('form').trigger('submit')
    await flushPromises()

    expect(page.text()).toContain('Na adres rodzic@example.com wysłaliśmy link')
    expect(page.get('strong').text()).toBe('uczen@example.com')
  })

  it('wraca do adresu konta', async () => {
    const change = vi.spyOn(weeklyApi, 'changeEmail').mockResolvedValue(SETTINGS)
    const page = await open({ ...SETTINGS, email: 'rodzic@example.com', own_address: false })

    await page.get('button[type="button"]').trigger('click')

    expect(change).toHaveBeenCalledWith('uczen@example.com')
  })
})
