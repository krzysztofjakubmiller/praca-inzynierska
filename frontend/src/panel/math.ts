export type Piece = { kind: 'text'; text: string } | { kind: 'math'; tex: string; display: boolean }

// Najpierw $$...$$ (wzór w osobnym wierszu), potem $...$. \$ to zwykły znak dolara.
const MATH = /\$\$([\s\S]+?)\$\$|(?<!\\)\$([\s\S]+?)(?<!\\)\$/g

function textPiece(text: string): Piece {
  return { kind: 'text', text: text.replace(/\\\$/g, () => '$') }
}

export function splitMath(text: string): Piece[] {
  const pieces: Piece[] = []
  let last = 0
  for (const match of text.matchAll(MATH)) {
    if (match.index > last) pieces.push(textPiece(text.slice(last, match.index)))
    const display = match[1] !== undefined
    pieces.push({ kind: 'math', tex: (display ? match[1] : match[2]) ?? '', display })
    last = match.index + match[0].length
  }
  if (last < text.length) pieces.push(textPiece(text.slice(last)))
  return pieces
}

// Ułamek w zdaniu KaTeX zmniejsza do ok. 70%, przez co na telefonie był nieczytelny. Arkusze CKE
// drukują ułamki w pełnej wielkości, więc \frac zmienia się w \dfrac. Ułamek w wykładniku albo
// indeksie zostaje mały, bo pełny byłby wyższy od podstawy potęgi.
export function fullSizeFractions(tex: string): string {
  let out = ''
  // Dla każdej otwartej klamry: czy otwiera wykładnik albo indeks.
  const groups: boolean[] = []
  for (let index = 0; index < tex.length; index++) {
    const char = tex[index]!
    const inScript = groups.includes(true) || /[\^_]\s*$/.test(out)
    if (char === '\\') {
      const command = /^\\(?:[a-zA-Z]+|.)/.exec(tex.slice(index))?.[0] ?? char
      out += command === '\\frac' && !inScript ? '\\dfrac' : command
      index += command.length - 1
      continue
    }
    if (char === '{') groups.push(inScript)
    if (char === '}') groups.pop()
    out += char
  }
  return spacedCases(out)
}

// Wiersze pod klamrą mają stałą wysokość, więc pełne ułamki z sąsiednich wierszy nachodziły na siebie.
function spacedCases(tex: string): string {
  return tex.replace(/\\begin\{cases\}[\s\S]*?\\end\{cases\}/g, (cases) =>
    cases.includes('\\dfrac') ? cases.replace(/\\\\(?!\[)/g, () => '\\\\[0.9em]') : cases,
  )
}

export interface MathTable {
  caption: string | null
  // rule: czy nad wierszem jest linia (\hline).
  rows: { cells: string[]; rule: boolean }[]
  align: string[]
  // Czy w komórkach są słowa, a nie same liczby z jednostkami.
  words: boolean
}

// Komórka jako tekst ze wzorami: \text{...} staje się zwykłym tekstem, który może się zawinąć.
function tableCell(tex: string): string {
  const cell = tex.replace(/\\hspace\{[^}]*\}/g, '').trim()
  // Po podziale na parzystych miejscach stoją wzory, a na nieparzystych zawartość \text.
  const parts = cell.split(/\\text(?:bf)?\{([^{}]*)\}/)
  const closed = (part: string) => part.split('{').length === part.split('}').length
  // \text wewnątrz innego polecenia, np. w indeksie: komórka zostaje jednym wzorem.
  if (!parts.every(closed)) return `$${cell}$`
  return parts
    .map((part, index) => {
      if (index % 2 === 0) return part.trim() && `$${part.trim()}$`
      // Krótka jednostka po liczbie zostaje z nią w jednym wierszu.
      return /^ \S{1,3}$/.test(part) ? part.replace(' ', '\u00a0') : part
    })
    .join('')
}

/**
 * Tabela z ramką zapisana w LaTeX-u. KaTeX nie zawija tekstu w komórkach, więc na telefonie
 * wychodziła poza ekran. Null, gdy to nie jest taka tabela albo ma złączone komórki.
 */
export function mathTable(tex: string): MathTable | null {
  const found = /\\begin\{array\}\{(\|[^}]*)\}([\s\S]*?)\\end\{array\}/.exec(tex)
  const body = found?.[2] ?? ''
  if (!found || !body.includes('\\hline') || /\\multicolumn|\\begin/.test(body)) return null
  const rows = body
    .split('\\\\')
    .filter((row) => row.replace(/\\hline/g, '').trim() !== '')
    .map((row) => ({
      rule: row.includes('\\hline'),
      cells: row
        .replace(/\\hline/g, '')
        .split(/(?<!\\)&/)
        .map(tableCell),
    }))
  return {
    caption: /\\textbf\{([^}]*)\}/.exec(tex.slice(0, found.index))?.[1] ?? null,
    rows,
    align: [...found[1]!.replace(/[^lcr]/g, '')],
    words: rows.some((row) =>
      row.cells.some((cell) => /\p{L}{4}/u.test(cell.replace(/\$[^$]*\$/g, ''))),
    ),
  }
}
