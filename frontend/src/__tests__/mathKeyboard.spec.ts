import { expect, it } from 'vitest'
import { addHideButton } from '@/mathKeyboard'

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
