import type { VirtualKeyboardKeycap, VirtualKeyboardLayout } from 'mathlive'
import type { Exam } from '@/config/exams'

type Key = string | Partial<VirtualKeyboardKeycap>

// Klawiatura do równań, osobna dla każdego egzaminu: są na niej tylko znaki, które występują
// w jego zadaniach. Polskie zapisy: tg, przecinek dziesiętny, przedziały z nawiasem ⟨.
// Na 123 są liczby, potęgi i nawiasy przedziałów, a znaki zbiorów (∪, ∩, ∈) razem w symbolach.
const BACKSPACE: Key = { label: '[backspace]', width: 1 }
const POWER = ['x', '#@^{2}', '#@^{#?}', '\\sqrt{#0}']
// Ułamek w zwykłej wielkości był wyższy od klawisza (klasa fraction w base.css go zmniejsza).
// Ułamek zawsze zaczyna się pusty: liczba wpisana przed nim zostaje całościami, jak w zeszycie
// (5, potem ułamek, daje 5 i 3/4). Sam ułamek wpisuje się od przycisku.
const FRACTION: Key = { latex: '\\frac{#?}{#?}', class: 'fraction' }
// Logarytm i pierwiastek z pustymi polami nie mieszczą się na klawiszu: logarytm ma sam napis,
// a pierwiastek mniejszą czcionkę.
const LOGARITHM: Key = { insert: '\\log_{#?}{#0}', label: 'log' }
const ROOT: Key = { latex: '\\sqrt[#?]{#0}', class: 'small' }
// Na egzaminie ósmoklasisty są tylko pierwiastki drugiego i trzeciego stopnia.
const CUBE_ROOT: Key = { latex: '\\sqrt[3]{#0}', class: 'small' }
// \notin rysuje się znakiem z innej czcionki niż \in, a \not\in tą samą, więc wyglądają jak para.
const NOT_IN: Key = { latex: '\\not\\in', insert: '\\not\\in' }
const FUNCTIONS = ['\\sin', '\\cos', '\\operatorname{tg}', LOGARITHM, ROOT]
// Granica ciągu. Wynik po znaku równości aplikacja czyta jak zwykłą liczbę.
const LIMIT: Key = { latex: '\\lim_{n\\to\\infty}', class: 'small' }

function numbers(left: Key[][], first: string): VirtualKeyboardLayout {
  const right = [
    ['7', '8', '9', first],
    ['4', '5', '6', '\\cdot'],
    ['1', '2', '3', '-'],
    ['0', ',', '+', BACKSPACE],
  ]
  return { label: '123', rows: left.map((row, index) => [...row, '[separator]', ...right[index]!]) }
}

function letters(symbols: string[]): VirtualKeyboardLayout {
  const row = (text: string) =>
    [...text].map((letter) => ({
      label: letter,
      class: 'hide-shift',
      shift: { label: letter.toUpperCase() },
    }))
  return {
    label: 'abc',
    rows: [
      symbols,
      row('qwertyuiop'),
      row('asdfghjkl'),
      ['[shift]', ...row('zxcvbnm'), '[backspace]'],
    ],
  }
}

const MATURA_NUMBERS = numbers(
  [
    POWER,
    [FRACTION, '|#0|', '\\pi', '\\infty'],
    ['(', ')', '\\langle', '\\rangle'],
    [';', '\\%', '[left]', '[right]'],
  ],
  '=',
)
const MATURA_LETTERS = letters(['\\alpha', '\\beta', '\\gamma', '\\delta', '\\Delta', '\\Omega'])

const LAYOUTS: Record<Exam['id'], VirtualKeyboardLayout[]> = {
  e8: [
    numbers(
      [
        POWER,
        [FRACTION, CUBE_ROOT, '|#0|', '\\pi'],
        ['(', ')', '\\%', '^{\\circ}'],
        [';', '=', '[left]', '[right]'],
      ],
      '\\div',
    ),
    letters(['\\alpha', '\\beta', '\\gamma', '\\delta', '<', '>', '\\le', '\\ge']),
  ],
  'matura-podstawowa': [
    MATURA_NUMBERS,
    {
      label: 'symbole',
      rows: [
        FUNCTIONS,
        ['<', '>', '\\le', '\\ge', '\\neq'],
        ['\\in', NOT_IN, '\\cup', '\\emptyset', '\\mathbb{R}'],
        ['f(x)', 'a_{#?}', '^{\\circ}', '[left]', '[right]', BACKSPACE],
      ],
    },
    MATURA_LETTERS,
  ],
  'matura-rozszerzona': [
    MATURA_NUMBERS,
    {
      label: 'symbole',
      rows: [
        [...FUNCTIONS, 'f(x)', LIMIT],
        ['<', '>', '\\le', '\\ge', '\\neq', 'a_{#?}'],
        ['\\in', NOT_IN, '\\cup', '\\cap', '\\setminus', '\\emptyset'],
        ['\\mathbb{R}', '\\mathbb{Z}', '^{\\circ}', '[left]', '[right]', BACKSPACE],
      ],
    },
    MATURA_LETTERS,
  ],
}

let loading: Promise<void> | null = null

// Egzamin z adresu strony, np. /e8/cwicz/ulamki. Tam, gdzie go nie ma, jest klawiatura
// rozszerzenia, bo ma najwięcej znaków.
function examLayouts(): VirtualKeyboardLayout[] {
  const exam = Object.keys(LAYOUTS).find((id) => location.pathname.split('/').includes(id))
  return LAYOUTS[(exam ?? 'matura-rozszerzona') as Exam['id']]
}

// MathLive ładuje się dopiero przy pierwszym edytorze równań, żeby nie spowalniać reszty stron.
export async function loadMathLive(): Promise<void> {
  loading ??= import('mathlive').then(({ MathfieldElement }) => {
    // Czcionki przychodzą z mathlive/fonts.css przez Vite, więc biblioteka ich nie szuka.
    MathfieldElement.fontsDirectory = null
    MathfieldElement.soundsDirectory = null
    window.mathVirtualKeyboard.addEventListener('geometrychange', makeRoom)
  })
  await loading
  window.mathVirtualKeyboard.layouts = examLayouts()
}

let sheet: HTMLElement | null = null

// Modalne okno (np. czat) leży nad całą stroną, a reszta strony nie przyjmuje wtedy dotyku.
// Klawiatura doczepiona do body byłaby pod oknem i nie dałoby się jej użyć, więc na czas
// otwarcia okna jest doczepiana do niego, a okno robi u dołu miejsce na jej wysokość, żeby
// nie zasłaniała pola. null przywraca body.
export async function keyboardInside(element: HTMLElement | null) {
  await loadMathLive()
  const keyboard = window.mathVirtualKeyboard
  if (sheet && !element) {
    sheet.style.paddingBottom = ''
    sheet.removeAttribute('data-keyboard')
  }
  document.body.style.paddingBottom = ''
  sheet = element
  keyboard.hide()
  keyboard.container = element ?? document.body
}

// Edytowane pole musi być nad klawiaturą, bo inaczej nie widać, co się wpisuje. Okno dostaje
// atrybut data-keyboard, żeby przy klawiaturze mogło urosnąć. Na zwykłej stronie klawiatura
// leży na wierzchu, więc strona dostaje u dołu miejsce na nią i przewija się, aż pole będzie
// nad klawiaturą.
function makeRoom() {
  const keyboard = window.mathVirtualKeyboard
  const room = sheet ?? document.body
  // boundingRect to same przyciski; tło klawiatury ma jeszcze odstępy u góry i u dołu.
  const backdrop = room.querySelector('.MLK__backdrop')?.getBoundingClientRect()
  const height = Math.max(backdrop?.height ?? 0, keyboard.boundingRect.height)
  room.style.paddingBottom = keyboard.visible ? `${height}px` : ''
  if (sheet) {
    sheet.toggleAttribute('data-keyboard', keyboard.visible)
    requestAnimationFrame(() => document.activeElement?.scrollIntoView({ block: 'nearest' }))
    return
  }
  requestAnimationFrame(() => {
    const field = document.activeElement
    if (!keyboard.visible || !field) return
    const hidden = field.getBoundingClientRect().bottom - (window.innerHeight - height) + 12
    if (hidden > 0) window.scrollBy({ top: hidden, behavior: 'smooth' })
  })
}
