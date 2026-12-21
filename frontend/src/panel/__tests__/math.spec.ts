import { describe, expect, it } from 'vitest'
import { breakableLists, fullSizeFractions, mathTable, splitMath } from '../math'

describe('breakableLists', () => {
  it.each([
    ['1, 2', '1,\\allowbreak  2'],
    ['(1, 2), (3, 4)', '(1, 2),\\allowbreak  (3, 4)'],
    ['0{,}5', '0{,}5'],
    ['\\{1, 2\\}', '\\{1,\\allowbreak  2\\}'],
    ['\\left[1, 2\\right]', '\\left[1, 2\\right]'],
    ['x \\in (1, 2]', 'x \\in (1, 2]'],
    ['a\\, b', 'a\\, b'],
    ['x\\text{),}', 'x\\text{),}'],
  ])('allows a line break after a comma between items: %s', (tex, expected) => {
    expect(breakableLists(tex)).toBe(expected)
  })
})

describe('splitMath', () => {
  it('leaves plain text alone', () => {
    expect(splitMath('Oblicz pole.')).toEqual([{ kind: 'text', text: 'Oblicz pole.' }])
  })

  it('finds inline and display formulas', () => {
    expect(splitMath('Liczba $\\log_2 8$ to\n$$x^2$$')).toEqual([
      { kind: 'text', text: 'Liczba ' },
      { kind: 'math', tex: '\\log_2 8', display: false },
      { kind: 'text', text: ' to' },
      { kind: 'math', tex: 'x^2', display: true },
    ])
  })

  it('drops empty lines around a display formula, but keeps other line breaks', () => {
    const texts = splitMath('Jeden\n\nDwa:\n\n$$x$$\n\nTrzy\n$y$\nCztery').flatMap((piece) =>
      piece.kind === 'text' ? [piece.text] : [],
    )
    expect(texts).toEqual(['Jeden\n\nDwa:', 'Trzy\n', '\nCztery'])
  })

  it('keeps a punctuation mark with the formula before it', () => {
    expect(splitMath('Punkty $S$, $T$ i $W$).')).toEqual([
      { kind: 'text', text: 'Punkty ' },
      { kind: 'math', tex: 'S\\text{,}', display: false },
      { kind: 'text', text: ' ' },
      { kind: 'math', tex: 'T', display: false },
      { kind: 'text', text: ' i ' },
      { kind: 'math', tex: 'W\\text{).}', display: false },
    ])
  })

  it('treats an escaped dollar as text', () => {
    expect(splitMath('Cena \\$5 i $x$')).toEqual([
      { kind: 'text', text: 'Cena $5 i ' },
      { kind: 'math', tex: 'x', display: false },
    ])
  })
})

describe('fullSizeFractions', () => {
  it('makes fractions full size', () => {
    expect(fullSizeFractions('\\frac{1}{2} + \\sqrt{\\frac{3}{4}}')).toBe(
      '\\dfrac{1}{2} + \\sqrt{\\dfrac{3}{4}}',
    )
  })

  it('keeps fractions in exponents and subscripts small', () => {
    const tex = '5^{\\frac{1}{4}} \\cdot 2^\\frac12 \\cdot a_{\\frac{n}{2}}'
    expect(fullSizeFractions(tex)).toBe(tex)
  })

  it('goes back to full size after the exponent closes', () => {
    expect(fullSizeFractions('x^{2} \\frac{1}{x}')).toBe('x^{2} \\dfrac{1}{x}')
  })

  it('spreads the rows of a case list with fractions', () => {
    expect(fullSizeFractions('\\begin{cases} \\frac{1}{2}x \\\\ x \\end{cases}')).toBe(
      '\\begin{cases} \\dfrac{1}{2}x \\\\[0.9em] x \\end{cases}',
    )
    const plain = '\\begin{cases} x-y=1 \\\\ x=2 \\end{cases}'
    expect(fullSizeFractions(plain)).toBe(plain)
  })
})

describe('mathTable', () => {
  it('reads a table with padding and units', () => {
    const tex =
      '\\def\\arraystretch{2.2}\\begin{array}{|l|c|}\\hline \\hspace{1em} \\text{róża} \\hspace{1em} & 8\\text{ zł} \\\\ \\hline x & 1{,}5 \\\\ \\hline \\end{array}'
    expect(mathTable(tex)).toEqual({
      caption: null,
      align: ['l', 'c'],
      words: true,
      rows: [
        { rule: true, cells: ['róża', '$8$\u00a0zł'] },
        { rule: true, cells: ['$x$', '$1{,}5$'] },
      ],
    })
  })

  it('reads the caption above a table and rows without a line', () => {
    const table = mathTable(
      '\\begin{array}{c} \\textbf{CENNIK} \\\\ \\begin{array}{|c|}\\hline 1 \\\\ 2 \\\\ \\hline \\end{array} \\end{array}',
    )
    expect(table?.caption).toBe('CENNIK')
    expect(table?.rows.map((row) => row.rule)).toEqual([true, false])
  })

  it('leaves arrays without a frame and joined cells to KaTeX', () => {
    expect(mathTable('\\begin{array}{c|c} 1 & 2 \\\\ \\hline 3 & 4 \\end{array}')).toBeNull()
    expect(
      mathTable('\\begin{array}{|c|c|}\\hline \\multicolumn{2}{|c|}{a} \\\\ \\hline \\end{array}'),
    ).toBeNull()
  })
})
