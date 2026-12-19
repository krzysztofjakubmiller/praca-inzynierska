import { describe, expect, it } from 'vitest'
import { rootSigns, textPieces, textSize } from '../figureText'

const plain = (text: string) =>
  textPieces(text)
    .map((piece) => piece.text)
    .join('')
    .replace(/\u00a0/g, ' ')

describe('textPieces', () => {
  it.each([
    ['$60^\\circ$', '60°'],
    ['$110^{\\circ}$', '110°'],
    ['$-2^\\circ\\mathrm{C}$', '−2°C'],
    ['$2\\sqrt{10}$', '2√10'],
    ['$14{:}50$', '14:50'],
    ['$1{,}5x + 18$', '1,5x + 18'],
    ['$P=(-3, 1)$', 'P = (−3, 1)'],
    ['$y=4x^2-7x+1$', 'y = 4x2 − 7x + 1'],
    ['$2{,}5\\text{ cm}$', '2,5 cm'],
    ['okrąg $\\mathcal{O}$', 'okrąg O'],
    ['Drugi taki sam produkt o $40\\%$ taniej', 'Drugi taki sam produkt o 40% taniej'],
  ])('reads %s', (text, expected) => {
    expect(plain(text)).toBe(expected)
  })

  it('slants letters but not digits', () => {
    expect(textPieces('$2\\alpha$').map((piece) => [piece.text, piece.italic])).toEqual([
      ['2', false],
      ['α', true],
    ])
  })

  it('draws a line over the number under a root', () => {
    expect(textPieces('$2\\sqrt{10}$').map((piece) => piece.line)).toEqual([
      null,
      null,
      'overline',
      'overline',
    ])
  })

  it('lowers an index and raises a power', () => {
    expect(textPieces('$K_1$')[1]).toMatchObject({ text: '1', rise: -0.2, size: 0.7 })
    expect(textPieces('$x^2$')[1]).toMatchObject({ text: '2', rise: 0.4, size: 0.7 })
  })

  it('puts the denominator under the numerator', () => {
    const [top, bottom, , rest] = textPieces('$\\frac{1}{9}m_0$')
    expect(top).toMatchObject({ text: '1', line: 'underline', back: 0 })
    expect(bottom!.rise).toBeLessThan(top!.rise)
    expect(bottom!.back).toBeGreaterThan(0)
    expect(rest).toMatchObject({ text: 'm', rise: 0, back: 0 })
  })
})

describe('rootSigns', () => {
  it('covers the whole number under the root and leaves out the one before it', () => {
    const [sign] = rootSigns('$2\\sqrt{10}$')
    const half = textSize('$2\\sqrt{10}$').width / 2

    expect(sign!.x).toBeCloseTo(-half + textSize('2').width)
    expect(sign!.x + sign!.width).toBeCloseTo(half)
    expect(rootSigns('$60^\\circ$')).toEqual([])
  })
})

describe('textSize', () => {
  it('counts spaces and wide letters, but not the LaTeX commands', () => {
    expect(textSize('$20$ cm').width).toBeCloseTo(textSize('$20\\text{ cm}$').width)
    expect(textSize('20 cm').width).toBeGreaterThan(textSize('20c').width + 1)
  })

  it('makes a fraction as wide as one digit and higher than a line', () => {
    const fraction = textSize('$\\frac{3}{2}$')
    expect(fraction.width).toBeLessThan(textSize('32').width)
    expect(fraction.height).toBe(2)
  })
})
