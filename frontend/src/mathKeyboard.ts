import type { VirtualKeyboardKeycap, VirtualKeyboardLayout } from 'mathlive'
import type { Exam } from '@/config/exams'
import type { ResultKind } from '@/practice'

type Key = string | Partial<VirtualKeyboardKeycap>
type Layout = { label: string; rows: Key[][] }

// Klawiatura do równań, osobna dla każdego egzaminu: są na niej tylko znaki, które występują
// w jego zadaniach. Polskie zapisy: tg, przecinek dziesiętny, przedziały z nawiasem [.
// Na 123 są liczby, potęgi i nawiasy przedziałów, a znaki zbiorów (∪, ∩, ∈) razem w symbolach.
const BACKSPACE: Key = { label: '[backspace]', width: 1 }
// W symbolach ostatni rząd ma mniej klawiszy, więc są szersze i rząd jest równy z resztą.
const wide = (label: string): Key => ({ label, width: 2 })
const WIDE_ACTIONS = ['[left]', '[right]', '[backspace]'].map(wide)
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
const GAP: Key = { class: 'separator', width: 0.5 }
// Zbiór z jedną liczbą, np. {0} między przedziałami.
const SET: Key = { insert: '\\{#?\\}', label: '{ }' }
// Granica ciągu. Wynik po znaku równości aplikacja czyta jak zwykłą liczbę.
const LIMIT: Key = { latex: '\\lim_{n\\to\\infty}', class: 'small' }

function numbers(left: Key[][], first: string): Layout {
  const right = [
    ['7', '8', '9', first],
    ['4', '5', '6', '\\cdot'],
    ['1', '2', '3', '-'],
    ['0', ',', '+', BACKSPACE],
  ]
  return { label: '123', rows: left.map((row, index) => [...row, '[separator]', ...right[index]!]) }
}

function letters(symbols: string[]): Layout {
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
    ['(', ')', '[', ']'],
    [';', '\\%', '[left]', '[right]'],
  ],
  '=',
)
const MATURA_LETTERS = letters(['\\alpha', '\\beta', '\\gamma', '\\delta', '\\Delta', '\\Omega'])

const LAYOUTS: Record<Exam['id'], Layout[]> = {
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
        [...FUNCTIONS, 'f(x)'],
        ['<', '>', '\\le', '\\ge', '\\neq', 'a_{#?}'],
        ['\\in', NOT_IN, '\\cup', '\\emptyset', '\\mathbb{R}', '^{\\circ}'],
        WIDE_ACTIONS,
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
        ['<', '>', '\\le', '\\ge', '\\neq', 'a_{#?}', '^{\\circ}'],
        ['\\in', NOT_IN, '\\cup', '\\cap', '\\setminus', '\\emptyset', '\\mathbb{R}'],
        ['\\mathbb{Z}', ...WIDE_ACTIONS],
      ],
    },
    MATURA_LETTERS,
  ],
}

// Klawisze do jednego rodzaju odpowiedzi, wspólne dla egzaminów: jedna karta i tylko to, co jest
// potrzebne w tym zapisie. Rodzaj, którego tu nie ma, dostaje klawiaturę egzaminu. Klawisze nie
// zależą od zadania, więc nie podpowiadają wyniku.
const KIND_KEYS: Partial<Record<ResultKind, Key[][]>> = {
  przedzial: [
    ['(', ')', '[', ']', GAP, '7', '8', '9'],
    [';', '\\cup', '\\infty', SET, GAP, '4', '5', '6'],
    [FRACTION, '\\sqrt{#0}', '\\emptyset', '\\mathbb{R}', GAP, '1', '2', '3'],
    ['[left]', '[right]', '-', '+', GAP, '0', ',', BACKSPACE],
  ],
}

let loading: Promise<void> | null = null

// Egzamin z adresu strony, np. /e8/cwicz/ulamki. Tam, gdzie go nie ma, jest klawiatura
// rozszerzenia, bo ma najwięcej znaków.
function currentExam(): Exam['id'] {
  const exam = Object.keys(LAYOUTS).find((id) => location.pathname.split('/').includes(id))
  return (exam ?? 'matura-rozszerzona') as Exam['id']
}

let chosen = ''

// Klawiatura jest jedna na całą stronę, więc klawisze zmieniają się przy wejściu w pole. Rodzaj
// odpowiedzi pole ma w atrybucie data-kind.
export function chooseKeys(field: HTMLElement) {
  const kind = field.dataset.kind as ResultKind | undefined
  const keys = kind && KIND_KEYS[kind]
  const name = keys ? kind : currentExam()
  if (name === chosen) return
  chosen = name
  const keyboard = window.mathVirtualKeyboard
  const layouts: VirtualKeyboardLayout[] = keys
    ? [{ label: '123', layers: [{ id: 'kind-keys', rows: keys }] }]
    : LAYOUTS[currentExam()]
  keyboard.layouts = layouts
  if (!keyboard.visible) return
  // Otwartą klawiaturę MathLive buduje od nowa w następnej klatce i nie wysyła wtedy zdarzeń.
  requestAnimationFrame(() => {
    addHideButton()
    makeRoom()
  })
}

function closeKeyboard() {
  const field = document.activeElement
  if (field instanceof HTMLElement && field.tagName === 'MATH-FIELD') field.blur()
  window.mathVirtualKeyboard.hide()
}

// Przycisk chowania stoi na górze, za nazwami kart. MathLive nie pozwala dodać tam własnego
// przycisku, a klawiaturę buduje od nowa przy każdym otwarciu, więc za każdym razem go wstawiamy.
export function addHideButton() {
  for (const tabs of document.querySelectorAll('.MLK__toolbar > .left')) {
    if (tabs.querySelector('.keyboard-hide')) continue
    const button = document.createElement('div')
    button.className = 'keyboard-hide'
    button.setAttribute('role', 'button')
    button.setAttribute('aria-label', 'Schowaj klawiaturę')
    button.innerHTML = '<svg><use href="#svg-keyboard-down" /></svg>'
    button.addEventListener('click', () => window.mathVirtualKeyboard.hide())
    tabs.append(button)
  }
}

// Dotknięcie strony poza polem i klawiaturą kończy wpisywanie, jak przy zwykłej klawiaturze.
// Przy przycisku klawiatura czeka na kliknięcie: schowana od razu zmniejsza okno, przycisk
// ucieka spod palca i kliknięcie przepada. Dlatego pole nie traci też fokusu przy mousedown.
export function closeOnOutsideTap(event: Event) {
  if (!window.mathVirtualKeyboard.visible) return
  const path = event.composedPath().filter((node) => node instanceof Element)
  if (path.some((node) => node.matches('math-field, .ML__keyboard'))) return
  if (event.type !== 'click' && path.some((node) => node.matches('button, label, a'))) {
    if (event.type === 'mousedown') event.preventDefault()
    return
  }
  closeKeyboard()
}

// MathLive ładuje się dopiero przy pierwszym edytorze równań, żeby nie spowalniać reszty stron.
export async function loadMathLive(): Promise<void> {
  loading ??= import('mathlive').then(({ MathfieldElement }) => {
    // Czcionki przychodzą z mathlive/fonts.css przez Vite, więc biblioteka ich nie szuka.
    MathfieldElement.fontsDirectory = null
    MathfieldElement.soundsDirectory = null
    window.mathVirtualKeyboard.addEventListener('geometrychange', makeRoom)
    window.mathVirtualKeyboard.addEventListener('virtual-keyboard-toggle', addHideButton)
    for (const type of ['pointerdown', 'mousedown', 'click']) {
      document.addEventListener(type, closeOnOutsideTap, true)
    }
    // W fazie przechwytywania, bo MathLive pokazuje klawiaturę w swojej obsłudze fokusu.
    document.addEventListener(
      'focus',
      ({ target }) => {
        if (target instanceof HTMLElement && target.matches('math-field')) chooseKeys(target)
      },
      true,
    )
  })
  await loading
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
  // Klawiatura schowana przyciskiem zostawiała zaznaczone pole. Sprawdzenie w następnej klatce,
  // bo przy przejściu do innego pola klawiatura chowa się tylko na chwilę.
  if (!keyboard.visible) {
    requestAnimationFrame(() => {
      if (!keyboard.visible) closeKeyboard()
    })
  }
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
