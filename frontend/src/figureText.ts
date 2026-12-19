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
// Szerokość cyfry w foncie aplikacji, potrzebna do ustawienia mianownika pod licznikiem.
const DIGIT_WIDTH = 0.555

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
        // Większy znak sięga do kreski nad liczbą.
        add('√', false, { size: 1.45 * style.size, rise: style.rise + 0.05 })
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
        pieces.push(
          ...mathPieces(inner, { ...style, rise: char === '^' ? 0.4 : -0.2, size: 0.7 }),
        )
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
      else add(sign, /[a-zA-Z]/.test(char))
    }
  }
  return pieces
}

// Przybliżone szerokości znaków w wysokościach czcionki.
const characterWidth = (char: string) =>
  /[\s.,·°()]/.test(char) ? 0.3 : /[mwMW]/.test(char) ? 0.9 : 0.6

/** Szerokość i wysokość napisu w wysokościach czcionki; ułamek jest wyższy niż jedna linia. */
export function textSize(text: string): { width: number; height: number } {
  const pieces = textPieces(text)
  const width = pieces.reduce((sum, piece) => {
    const characters = [...piece.text].reduce((total, char) => total + characterWidth(char), 0)
    return sum + (characters - piece.back) * piece.size
  }, 0)
  return { width, height: pieces.some((piece) => piece.line === 'underline') ? 2 : 1 }
}

/** Napis z rysunku ($60^\circ$, $2\sqrt{3}$, $K_1$) podzielony na kawałki tekstu SVG. */
export function textPieces(text: string): TextPiece[] {
  return splitMath(text).flatMap((piece) =>
    piece.kind === 'math'
      ? mathPieces(piece.tex, PLAIN)
      : [{ text: piece.text.replace(/\s/g, SPACE), math: false, italic: false, ...PLAIN }],
  )
}
