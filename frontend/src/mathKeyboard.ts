import type { MathfieldElement, VirtualKeyboardLayout } from 'mathlive'
import type { Exam } from '@/config/exams'
import { answerKeys, EXAM_KEYS, type Layout } from '@/keyboardKeys'

let loading: Promise<void> | null = null

// Egzamin z adresu strony, np. /e8/cwicz/ulamki. Tam, gdzie go nie ma, jest klawiatura
// rozszerzenia, bo ma najwięcej znaków.
function currentExam(): Exam['id'] {
  const exam = Object.keys(EXAM_KEYS).find((id) => location.pathname.split('/').includes(id))
  return (exam ?? 'matura-rozszerzona') as Exam['id']
}

// Klawiatura do jednego rodzaju odpowiedzi ma mało klawiszy, więc są tak szerokie, jak pozwala
// ekran (base.css liczy to z liczby kolumn).
function largeKeys({ label, rows }: Layout, index: number): VirtualKeyboardLayout {
  const id = `answer-keys-${index}`
  const columns = Math.max(
    ...rows.map((row) =>
      row.reduce((sum, key) => sum + ((typeof key === 'object' && key.width) || 1), 0),
    ),
  )
  return { label, layers: [{ id, rows, style: `#${id} { --columns: ${columns} }` }] }
}

let chosen = ''

// Klawiatura jest jedna na całą stronę, więc klawisze zmieniają się przy wejściu w pole. Nazwę
// swojej klawiatury pole ma w atrybucie data-keys, a bez niej dostaje klawiaturę egzaminu.
export function chooseKeys(field: HTMLElement) {
  const own = answerKeys(field.dataset.keys)
  const name = own ? field.dataset.keys! : currentExam()
  if (name === chosen) return
  chosen = name
  const keyboard = window.mathVirtualKeyboard
  keyboard.layouts = own ? own.map(largeKeys) : EXAM_KEYS[currentExam()]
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

// Menu MathLive (macierze, kolory, tryby) otwierało się przy przytrzymaniu pola palcem. Biblioteka
// pozwala je opróżnić dopiero, gdy pole jest już na stronie, więc nie da się tego ustawić
// w szablonie.
export function emptyMenu({ target }: Event) {
  const field = target as MathfieldElement
  if (field.matches('math-field')) field.menuItems = []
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
    document.addEventListener('mount', emptyMenu)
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
