import type { VirtualKeyboardKeycap } from 'mathlive'
import type { Exam } from '@/config/exams'
import type { ResultKind } from '@/practice'

type Key = string | Partial<VirtualKeyboardKeycap>
export type Layout = { label: string; rows: Key[][] }

// Klawiatura do równań, osobna dla każdego egzaminu: są na niej tylko znaki, które występują
// w jego zadaniach. Polskie zapisy: tg, przecinek dziesiętny, przedziały z nawiasem [.
// Na 123 są liczby, potęgi i nawiasy przedziałów, a znaki zbiorów (∪, ∩, ∈) razem w symbolach.
const BACKSPACE: Key = { label: '[backspace]', width: 1 }
// W symbolach ostatni rząd ma mniej klawiszy, więc są szersze i rząd jest równy z resztą.
const wide = (label: string): Key => ({ label, width: 2 })
// Dwie strzałki na pięć kolumn. Szerokość w25 jest w base.css, bo MathLive ma tylko 2 i 5.
const WIDE_ARROWS = ['[left]', '[right]'].map((label) => ({
  label,
  class: 'action hide-shift w25',
}))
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

export const EXAM_KEYS: Record<Exam['id'], Layout[]> = {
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

// Prostsze klawiatury do odpowiedzi jednego rodzaju. Wybiera je rodzaj odpowiedzi i temat, a nie
// zadanie, żeby brak klawisza nie zdradzał, jaki jest wynik. Jednostek i nazwy przed znakiem
// równości serwer nie wymaga, więc nie ma do nich klawiszy.
const GAP: Key = { class: 'separator', width: 0.5 }
const EMPTY: Key = { class: 'separator', width: 1 }
const SQUARE = '#@^{2}'
const POWER_OF = '#@^{#?}'
const SQUARE_ROOT = '\\sqrt{#0}'
// Zbiór z jedną liczbą, np. {0} między przedziałami.
const SET: Key = { insert: '\\{#?\\}', label: '{ }' }
// Dwa szersze klawisze zajmują tyle miejsca co trzy zwykłe.
const FRACTION_AND_ROOT: Key[] = [
  { ...FRACTION, width: 1.5 },
  { latex: SQUARE_ROOT, width: 1.5 },
]
const ARROWS: Key[] = [
  { label: '[left]', width: 1.5 },
  { label: '[right]', width: 1.5 },
]
const DIGITS: Key[][] = [
  ['7', '8', '9'],
  ['4', '5', '6'],
  ['1', '2', '3'],
  ['0', ',', BACKSPACE],
]

function card(left: Key[][]): Layout {
  return { label: '123', rows: left.map((row, index) => [...row, GAP, ...DIGITS[index]!]) }
}

const ANSWER_KEYS = {
  cyfry: [{ label: '123', rows: DIGITS }],
  ulamek: [card([[FRACTION], [EMPTY], ['[left]'], ['[right]']])],
  liczba: [card([['-'], [FRACTION], ['[left]'], ['[right]']])],
  'liczba-z-potega': [
    card([
      [{ latex: '\\cdot', width: 2 }],
      [{ ...FRACTION, width: 2 }],
      [{ latex: POWER_OF, width: 2 }],
      ['[left]', '[right]'],
    ]),
  ],
  'liczba-z-pierwiastkiem': [
    card([
      ['(', ')'],
      ['-', '+'],
      [FRACTION, SQUARE_ROOT],
      ['[left]', '[right]'],
    ]),
  ],
  'liczba-z-pi': [card([['(', ')', '^{\\circ}'], ['-', '+', '\\pi'], FRACTION_AND_ROOT, ARROWS])],
  // Bez plusa i mnożenia, bo da się nimi przepisać działanie z polecenia zamiast je policzyć.
  potegi: [
    card([
      [{ latex: '-', width: 2 }],
      [FRACTION, SQUARE_ROOT],
      [{ latex: POWER_OF, width: 2 }],
      ['[left]', '[right]'],
    ]),
  ],
  'kilka-liczb': [
    card([[{ latex: ';', width: 2 }], ['-', '+'], [FRACTION, SQUARE_ROOT], ['[left]', '[right]']]),
  ],
  granica: [
    card([
      [{ latex: '\\infty', width: 2 }],
      ['-', '+'],
      [FRACTION, SQUARE_ROOT],
      ['[left]', '[right]'],
    ]),
  ],
  'rownanie-trygonometryczne': [
    card([
      [';', 'k'],
      ['-', '+'],
      [FRACTION, '\\pi'],
      ['[left]', '[right]'],
    ]),
  ],
  punkt: [
    card([
      ['(', ';', ')'],
      [
        { latex: '-', width: 1.5 },
        { latex: '+', width: 1.5 },
      ],
      FRACTION_AND_ROOT,
      ARROWS,
    ]),
  ],
  przedzial: [
    card([
      ['(', ')', '[', ']', SET],
      ['\\cup', '\\setminus', ';', '\\infty', '\\mathbb{R}'],
      ['-', '+', FRACTION, SQUARE_ROOT, '\\emptyset'],
      WIDE_ARROWS,
    ]),
  ],
  rownanie: [
    card([
      ['x', 'y', '='],
      ['(', ')', SQUARE],
      ['-', '+', FRACTION],
      ['[left]', '[right]', SQUARE_ROOT],
    ]),
  ],
  // We wzorze bywa dowolna litera, więc tylko ta klawiatura ma drugą kartę.
  wzor: [
    card([
      ['x', 'a', 'n', '\\pi'],
      ['(', ')', '|#0|', FRACTION],
      [SQUARE, POWER_OF, SQUARE_ROOT, '\\cdot'],
      ['[left]', '[right]', '-', '+'],
    ]),
    letters(['(', ')', SQUARE, '\\cdot', '-', '+', '[left]', '[right]']),
  ],
} satisfies Record<string, Layout[]>

export type AnswerKeys = keyof typeof ANSWER_KEYS

export function answerKeys(name: string | undefined): Layout[] | undefined {
  return ANSWER_KEYS[name as AnswerKeys]
}

const KIND_KEYS: Record<Exclude<ResultKind, 'liczba'>, AnswerKeys> = {
  wartosci: 'kilka-liczb',
  przedzial: 'przedzial',
  punkt: 'punkt',
  punkty: 'punkt',
  serie: 'rownanie-trygonometryczne',
  rownanie: 'rownanie',
  wyrazenie: 'wzor',
}

// Przy jednej liczbie o klawiszach decyduje temat: cena nie wyjdzie ujemna ani z pierwiastkiem,
// a w stereometrii bywa i pierwiastek, i π. Pierwiastek jest też tam, gdzie łatwo go dostać przez
// pomyłkę w rachunkach. Ten sam temat na podstawie bywa prostszy niż na rozszerzeniu i wtedy ma
// osobny wpis z nazwą egzaminu. Temat spoza listy dostaje klawiaturę egzaminu.
const NUMBER_TOPICS: Partial<Record<AnswerKeys, string[]>> = {
  cyfry: [
    'czas-predkosc-skala',
    'katy-i-symetria',
    'matura-podstawowa/kombinatoryka',
    'podzielnosc',
    'procenty',
    'procenty-i-ceny',
    'proporcje',
    'rownania-i-zadania-tekstowe',
    'srednia',
    'uklad-rownan',
  ],
  ulamek: ['matura-podstawowa/rachunek-prawdopodobienstwa', 'prawdopodobienstwo'],
  liczba: [
    'dowody-algebra',
    'fundamenty',
    'funkcja-liniowa',
    'inne-funkcje',
    'matura-podstawowa/optymalizacja',
    'os-liczbowa',
    'uklad-wspolrzednych',
    'ulamki',
    'wyrazenia',
  ],
  granica: ['granice'],
  'liczba-z-potega': ['kombinatoryka', 'rachunek-prawdopodobienstwa'],
  'liczba-z-pierwiastkiem': [
    'algebra',
    'bryly',
    'ciagi',
    'dlugosci-i-obwody',
    'funkcja-kwadratowa',
    'geometria-analityczna',
    'nieskonczonosc-w-ciagach',
    'pochodna',
    'pola',
    'rownania-nierownosci',
    'statystyka',
    'trojkaty-i-czworokaty',
    'wartosc-bezwzgledna',
    'wielomiany',
    'wykresy',
    'wzory-vieta',
  ],
  'liczba-z-pi': ['okregi', 'optymalizacja', 'planimetria', 'stereometria', 'trygonometria'],
  potegi: ['funkcja-wykladnicza', 'logarytmy', 'pierwiastki', 'potegi'],
}

export function keysFor(kind: ResultKind, exam: string, topic: string): AnswerKeys | undefined {
  if (kind === 'wartosci' && topic === 'trygonometria') return 'rownanie-trygonometryczne'
  if (kind !== 'liczba') return KIND_KEYS[kind]
  const names = Object.keys(NUMBER_TOPICS) as AnswerKeys[]
  const having = (entry: string) => names.find((name) => NUMBER_TOPICS[name]!.includes(entry))
  return having(`${exam}/${topic}`) ?? having(topic)
}
