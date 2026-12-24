import { afterEach, expect, it, vi } from 'vitest'
import { addHideButton, chooseKeys, closeOnOutsideTap } from '@/mathKeyboard'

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

it('daje własne klawisze przedziałom, a reszcie pól klawiaturę egzaminu', () => {
  const keyboard = { visible: false, layouts: [] as { label: string }[] }
  vi.stubGlobal('mathVirtualKeyboard', keyboard)
  const cards = (kind?: string) => {
    const field = document.createElement('math-field')
    if (kind) field.dataset.kind = kind
    chooseKeys(field)
    return keyboard.layouts.map((layout) => layout.label)
  }

  expect(cards('przedzial')).toEqual(['123'])
  expect(cards('liczba')).toEqual(['123', 'symbole', 'abc'])
  cards('przedzial')
  // Wzór w rozmowie z Konduktorem nie ma rodzaju odpowiedzi.
  expect(cards()).toEqual(['123', 'symbole', 'abc'])
})
