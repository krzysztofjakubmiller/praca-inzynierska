import { splitMath } from '@/panel/math'

// Kawałek napisu na rysunku. rise i size w wysokościach czcionki całego napisu: rise podnosi
// kawałek nad linię pisma, size go zmniejsza. back cofa kawałek w lewo (mianownik pod licznik).
export interface TextPiece {
  text: string
  math: boolean
  italic: boolean
  rise: number
  size: number
  line: 'overline' | 'underline' | null
  back: number
}

const SYMBOLS: Record<string, string> = {
  alpha: 'α',
  beta: 'β',
  gamma: 'γ',
  delta: 'δ',
  pi: 'π',
  varphi: 'φ',
  phi: 'φ',
  circ: '°',
  cdot: '·',
  quad: '\u00a0',
}
const GREEK = /[α-ω]/
const SPACE = '\u00a0'
// Szerokość cyfry w foncie aplikacji przy cyfrach równej szerokości (FigureLabel.vue), potrzebna
// do ustawienia mianownika pod licznikiem.
const DIGIT_WIDTH = 0.6

type Style = Pick<TextPiece, 'rise' | 'size' | 'line' | 'back'>
const PLAIN: Style = { rise: 0, size: 1, line: null, back: 0 }

// Zawartość klamry zaczynającej się w start albo pojedynczy znak lub polecenie bez klamry.
function group(tex: string, start: number): { inner: string; end: number } {
  if (tex[start] !== '{') {
    const inner = /^\\[a-zA-Z]+|^[\s\S]/.exec(tex.slice(start))?.[0] ?? ''
    return { inner, end: start + inner.length }
  }
  let depth = 0
  for (let index = start; index < tex.length; index++) {
    if (tex[index] === '{') depth++
    if (tex[index] === '}' && --depth === 0) {
      return { inner: tex.slice(start + 1, index), end: index + 1 }
    }
  }
  return { inner: tex.slice(start + 1), end: tex.length }
}

function mathPieces(tex: string, style: Style): TextPiece[] {
  const pieces: TextPiece[] = []
  const add = (text: string, italic = false, own: Partial<Style> = {}) =>
    pieces.push({ text, math: true, italic, ...style, ...own })

  let index = 0
  while (index < tex.length) {
    const char = tex[index]!
    if (char === '\\') {
      const command = /^\\([a-zA-Z]+|[\s\S])/.exec(tex.slice(index))?.[1] ?? ''
      index += command.length + 1
      if (command === 'sqrt') {
        const { inner, end } = group(tex, index)
        add('√')
        pieces.push(...mathPieces(inner, { ...style, line: 'overline' }))
        index = end
      } else if (command === 'frac' || command === 'dfrac') {
        const top = group(tex, index)
        const bottom = group(tex, top.end)
        pieces.push(...mathPieces(top.inner, { ...style, rise: 0.5, line: 'underline' }))
        const back = ((top.inner.length + bottom.inner.length) / 2) * DIGIT_WIDTH
        mathPieces(bottom.inner, { ...style, rise: -0.55 }).forEach((piece, position) =>
          pieces.push({ ...piece, back: position === 0 ? back : 0 }),
        )
        // Odstęp, żeby następny znak nie dotykał ułamka.
        if (bottom.end < tex.length) add('\u2009')
        index = bottom.end
      } else if (['text', 'mathrm', 'mathcal'].includes(command)) {
        const { inner, end } = group(tex, index)
        add(inner.replace(/\s/g, SPACE), command === 'mathcal')
        index = end
      } else {
        const symbol = SYMBOLS[command] ?? command
        add(symbol, GREEK.test(symbol))
      }
    } else if (char === '^' || char === '_') {
      const { inner, end } = group(tex, index + 1)
      if (inner === '\\circ') add('°')
      else {
        pieces.push(...mathPieces(inner, { ...style, rise: char === '^' ? 0.4 : -0.2, size: 0.7 }))
      }
      index = end
    } else {
      index++
      if (/[{}\s]/.test(char)) continue
      // Minus na początku albo po nawiasie to znak liczby, a nie odejmowanie.
      const before = pieces[pieces.length - 1]?.text ?? ''
      const binary = /[+\-=]/.test(char) && before !== '' && !/[(=,]\u00a0?$/.test(before)
      const sign = char === '-' ? '−' : char
      if (binary) add(`${SPACE}${sign}${SPACE}`)
      else if (char === ',' && tex[index] !== '}') add(`,${SPACE}`)
      // Prim pochylony razem z literą, bo prosty wchodzi na jej górę.
      else add(sign, /[a-zA-Z']/.test(char))
    }
  }
  return pieces
}

// Przybliżone szerokości znaków w wysokościach czcionki.
function characterWidth(char: string): number {
  if (/[\s.,·']/.test(char)) return 0.25
  if (/[°()]/.test(char)) return 0.45
  if (char === '√') return 0.55
  if (/[mwMW]/.test(char)) return 0.95
  return /[A-Z]/.test(char) ? 0.7 : 0.6
}

const pieceWidth = (piece: TextPiece) =>
  [...piece.text].reduce((sum, char) => sum + characterWidth(char), 0) * piece.size

/** Szerokość i wysokość napisu w wysokościach czcionki; ułamek jest wyższy niż jedna linia. */
export function textSize(text: string): { width: number; height: number } {
  const pieces = textPieces(text)
  const width = pieces.reduce((sum, piece) => sum + pieceWidth(piece) - piece.back * piece.size, 0)
  return { width, height: pieces.some((piece) => piece.line === 'underline') ? 2 : 1 }
}

export interface MathLine {
  kind: 'root' | 'fraction'
  x: number
  width: number
}

/** Pierwiastki i kreski ułamkowe, licząc od środka napisu, w wysokościach czcionki. */
export function mathLines(text: string): MathLine[] {
  const lines: MathLine[] = []
  let x = -textSize(text).width / 2
  let before: TextPiece['line'] = null
  for (const piece of textPieces(text)) {
    const last = lines[lines.length - 1]
    if (piece.back && last) {
      // Mianownik szerszy od licznika wydłuża kreskę po równo w obie strony.
      const wider = Math.max(0, 2 * (piece.back - last.width))
      last.x -= wider / 2
      last.width += wider
    }
    x -= piece.back * piece.size
    const width = pieceWidth(piece)
    if (piece.text === '√') lines.push({ kind: 'root', x, width })
    else if (piece.line === 'underline' && before !== 'underline') {
      lines.push({ kind: 'fraction', x, width })
    } else if (piece.line && last) last.width += width
    before = piece.line
    x += width
  }
  return lines
}

// Liczba z jednostką wygląda tak samo, czy zapisano ją jako „5 cm”, czy „$5$ cm”.
const MEASURE = /^\s*(\d.*|(mm|cm|dm|m|km)\s*)$/

/** Napis z rysunku ($60^\circ$, $2\sqrt{3}$, $K_1$) podzielony na kawałki tekstu SVG. */
export function textPieces(text: string): TextPiece[] {
  return splitMath(text).flatMap((piece) =>
    piece.kind === 'math'
      ? mathPieces(piece.tex, PLAIN)
      : [{ text: piece.text.replace(/\s/g, SPACE), math: MEASURE.test(piece.text), italic: false, ...PLAIN }],
  )
}
