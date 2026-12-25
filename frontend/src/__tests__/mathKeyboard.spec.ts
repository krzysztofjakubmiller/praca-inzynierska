import { afterEach, expect, it, vi } from 'vitest'
import { answerKeys, keysFor } from '@/keyboardKeys'
import { addHideButton, chooseKeys, closeOnOutsideTap, emptyMenu } from '@/mathKeyboard'

afterEach(() => vi.unstubAllGlobals())

it('wstawia przycisk chowania za nazwami kart, po jednym na każdej karcie', () => {
  const card = '<div class="MLK__toolbar"><div class="left"><div>123</div></div></div>'
  document.body.innerHTML = card + card

  addHideButton()
  addHideButton()

  for (const tabs of document.querySelectorAll('.left')) {
    expect(tabs.children).toHaveLength(2)
    expect(tabs.lastElementChild!.getAttribute('aria-label')).toBe('Schowaj klawiaturę')
  }
})

it('przy przycisku chowa klawiaturę dopiero po kliknięciu, a poza nim od razu', () => {
  document.body.innerHTML = '<p>Treść</p><button>Wyślij</button>'
  const keyboard = { visible: true, hide: vi.fn<() => void>() }
  vi.stubGlobal('mathVirtualKeyboard', keyboard)
  const tap = (selector: string, type: string) => {
    const event = new MouseEvent(type, { bubbles: true, cancelable: true })
    document.addEventListener(type, closeOnOutsideTap, { capture: true, once: true })
    document.querySelector(selector)!.dispatchEvent(event)
    return event
  }

  tap('button', 'pointerdown')
  expect(tap('button', 'mousedown').defaultPrevented).toBe(true)
  expect(keyboard.hide).not.toHaveBeenCalled()
  tap('button', 'click')
  expect(keyboard.hide).toHaveBeenCalledTimes(1)

  tap('p', 'pointerdown')
  expect(keyboard.hide).toHaveBeenCalledTimes(2)
})

it('opróżnia menu pola, gdy pole pojawia się na stronie', () => {
  document.body.innerHTML = '<math-field></math-field>'
  document.addEventListener('mount', emptyMenu, { once: true })
  const field = document.querySelector('math-field')!

  field.dispatchEvent(new Event('mount', { bubbles: true }))

  expect(field).toHaveProperty('menuItems', [])
})

it('daje polu jego klawiaturę, a bez nazwy klawiaturę egzaminu', () => {
  const keyboard = { visible: false, layouts: [] as { label: string }[] }
  vi.stubGlobal('mathVirtualKeyboard', keyboard)
  const cards = (keys?: string) => {
    const field = document.createElement('math-field')
    if (keys) field.dataset.keys = keys
    chooseKeys(field)
    return keyboard.layouts.map((layout) => layout.label)
  }

  expect(cards('przedzial')).toEqual(['123'])
  expect(cards('wzor')).toEqual(['123', 'abc'])
  // Wzór w rozmowie z Konduktorem nie ma nazwy klawiatury.
  expect(cards()).toEqual(['123', 'symbole', 'abc'])
})

it('wybiera klawiaturę według rodzaju odpowiedzi i tematu', () => {
  const basic = 'matura-podstawowa'
  const extended = 'matura-rozszerzona'
  expect(keysFor('liczba', 'e8', 'procenty-i-ceny')).toBe('cyfry')
  expect(keysFor('liczba', 'e8', 'os-liczbowa')).toBe('liczba')
  expect(keysFor('liczba', basic, 'stereometria')).toBe('liczba-z-pi')
  expect(keysFor('liczba', basic, 'optymalizacja')).toBe('liczba')
  expect(keysFor('liczba', extended, 'optymalizacja')).toBe('liczba-z-pi')
  expect(keysFor('liczba', basic, 'rachunek-prawdopodobienstwa')).toBe('ulamek')
  expect(keysFor('liczba', extended, 'rachunek-prawdopodobienstwa')).toBe('liczba-z-potega')
  expect(keysFor('liczba', basic, 'kombinatoryka')).toBe('cyfry')
  expect(keysFor('liczba', extended, 'granice')).toBe('granica')
  expect(keysFor('liczba', extended, 'nowy-temat')).toBeUndefined()
  expect(keysFor('wartosci', extended, 'wzory-vieta')).toBe('kilka-liczb')
  expect(keysFor('wartosci', extended, 'trygonometria')).toBe('rownanie-trygonometryczne')
  expect(keysFor('punkty', extended, 'geometria-analityczna')).toBe('punkt')
  expect(keysFor('wyrazenie', extended, 'optymalizacja')).toBe('wzor')
})

it.each([
  'cyfry',
  'ulamek',
  'liczba',
  'liczba-z-potega',
  'liczba-z-pierwiastkiem',
  'liczba-z-pi',
  'potegi',
  'kilka-liczb',
  'granica',
  'rownanie-trygonometryczne',
  'punkt',
  'przedzial',
  'rownanie',
  'wzor',
])('klawiatura „%s” ma równe rzędy i wszystkie cyfry', (name) => {
  const rows = answerKeys(name)![0]!.rows
  const widths = rows.map((row) =>
    row.reduce((sum, key) => {
      if (typeof key === 'string') return sum + 1
      return sum + (key.class?.includes('w25') ? 2.5 : (key.width ?? 1))
    }, 0),
  )

  const signs = rows.flat().map((key) => (typeof key === 'object' ? key.latex : key))

  expect(new Set(widths).size).toBe(1)
  expect(signs).toEqual(expect.arrayContaining([...'0123456789', ',']))
})
