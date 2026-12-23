import { ref } from 'vue'
import { API_URL } from '@/access'
import type { Figures } from '@/figures'
import type { Difficulty, MapProgress } from '@/maps/types'

export type AnswerFormat =
  'wielokrotny-wybor' | 'prawda-falsz' | 'dobieranie' | 'dwa-wybory' | 'otwarte'
export type PracticeMode = 'cwiczenie' | 'losowe' | 'powtorka'
/** Tryb zapisanego rozwiązania: ćwiczenia albo zadanie z oddanego arkusza. */
export type SolutionMode = PracticeMode | 'arkusz'
export type Rating = 'latwy' | 'sredni' | 'trudny' | 'bardzo-trudny'

// Kształty stacji z mapy: od koła (łatwy) do pięciokąta (bardzo trudny).
export const RATINGS: { rating: Rating; name: string; shape: Difficulty }[] = [
  { rating: 'latwy', name: 'Łatwe', shape: 0 },
  { rating: 'sredni', name: 'Średnie', shape: 1 },
  { rating: 'trudny', name: 'Trudne', shape: 2 },
  { rating: 'bardzo-trudny', name: 'Bardzo trudne', shape: 3 },
]

/** Wynik zadania otwartego, np. „Częściowo dobrze 1/2 pkt”. */
export function openResult(points: number, maxPoints: number): string {
  const word = points === maxPoints ? 'Dobrze' : points ? 'Częściowo dobrze' : 'Źle'
  return `${word} ${points}/${maxPoints} pkt`
}

/** Zadanie z połową punktów albo mniej ma szybko wrócić, więc nie może być „Średnie”. */
export function canRate(rating: Rating, points: number, maxPoints: number) {
  if (rating === 'latwy') return points === maxPoints
  if (rating === 'sredni') return points * 2 > maxPoints
  return true
}

export type ResultKind =
  'liczba' | 'wartosci' | 'przedzial' | 'punkt' | 'punkty' | 'serie' | 'rownanie' | 'wyrazenie'

/** Pole na wynik końcowy zadania otwartego; part i points tylko przy kilku częściach. */
export interface ResultField {
  part?: string
  label?: string
  kind: ResultKind
  points?: number
}

/** Zadanie w postaci dla ucznia: bez klucza, który przychodzi dopiero po sprawdzeniu. */
export interface PracticeTask {
  id: number
  exam: string
  topic: string
  topic_name: string
  topic_number: number
  /** Pozycja w temacie, od najnowszego arkusza; przesuwa się, gdy dochodzą nowe zadania. */
  number_in_topic: number | null
  source: string
  year: number
  /** Rok formuły CKE: 2015 albo 2023. */
  formula: number
  number: number
  subnumber: number | null
  max_points: number
  content: string
  answer_format: AnswerFormat
  choices: Record<string, string> | null
  connector: string | null
  figures: Figures | null
  /** Tylko przy zadaniu otwartym; pusta lista to dowód. */
  results?: ResultField[]
  /** Liczby wariantu z powtórki; serwer składa z nich wariant przy sprawdzaniu i dla AI. */
  variant?: TaskVariant | null
}

export type TaskVariant = Record<string, number | string>

// Pole variant tylko przy wariancie, więc zapytania o oryginał wyglądają jak dotąd.
function withVariant(variant: TaskVariant | null | undefined): { variant?: TaskVariant } {
  return variant ? { variant } : {}
}

export interface Checked {
  id: number
  points: number
  max_points: number
  answer: string
  /** Odpowiedź oddana jako zdjęcie albo opis na czacie: ostateczna, bez kolejnych ocen. */
  photo?: boolean
  chat?: boolean
  /** Rozwiązanie opisane na czacie po złym wyniku; opis ocenia się raz. */
  told?: boolean
  /** Czy zdjęcie może jeszcze raz przeczytać mocniejszy model. */
  can_reread?: boolean
  /** Zadanie otwarte: czy każdy wpisany wynik jest dobry, w kolejności pól. */
  correct?: boolean[] | null
}

// Odpowiedź serwera z komunikatami do pokazania uczniowi, np. przy złych punktach. Status 401
// znaczy, że nikt nie jest zalogowany, i strona prowadzi wtedy do logowania.
export class Rejected extends Error {
  constructor(
    readonly status: number,
    readonly problems: string[],
  ) {
    super(problems.join('\n'))
  }
}

// Przy niedziałającym AI albo skończonym limicie uczeń nie ma czekać: zadanie da się
// skończyć bez AI. Ponowienie ma sens tylko przy chwilowej awarii, nie przy limicie.
export function aiProblem(error: unknown, otherwise: string): { text: string; retry: boolean } {
  if (error instanceof Rejected && error.status === 429) {
    return {
      text: 'Dzisiejszy limit pytań do AI się skończył, wróć jutro. Możesz przejść dalej i ocenić trudność zadania.',
      retry: false,
    }
  }
  if (error instanceof Rejected && error.status === 503) {
    return {
      text: 'Usługi AI chwilowo nie działają. Możesz przejść dalej i ocenić trudność zadania.',
      retry: true,
    }
  }
  if (error instanceof Rejected) return { text: error.problems.join(' '), retry: true }
  return { text: otherwise, retry: true }
}

function send(path: string, body?: object): Promise<Response> {
  return sendTo(`/api/practice${path}`, body)
}

export function sendTo(url: string, body?: object): Promise<Response> {
  return fetch(`${API_URL}${url}`, {
    method: body ? 'POST' : 'GET',
    body: body ? JSON.stringify(body) : undefined,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
  })
}

export async function failure(response: Response): Promise<Error> {
  const data = await response.json().catch(() => null)
  if (
    Array.isArray(data?.detail) &&
    data.detail.every((item: unknown) => typeof item === 'string')
  ) {
    return new Rejected(response.status, data.detail)
  }
  return new Error(`backend odpowiedział kodem ${response.status}`)
}

async function request<T>(path: string, body?: object): Promise<T> {
  const response = await send(path, body)
  if (!response.ok) throw await failure(response)
  return (await response.json().catch(() => null)) as T
}

function query(params: Record<string, string | number | boolean | (string | number)[]>) {
  const pairs = Object.entries(params).flatMap(([key, value]) =>
    (Array.isArray(value) ? value : [value]).map((item) => `${key}=${encodeURIComponent(item)}`),
  )
  return pairs.length ? `?${pairs.join('&')}` : ''
}

export interface TopicFilter {
  code: string
  name: string
}

/** Które zadanie tematu jest następne: o kolejnym numerze albo losowe nierobione. */
export type TaskOrder = 'po-kolei' | 'losowo'

const ORDER_KEY = 'kolejnosc-zadan'

// Tak jak widok mapy: wybór zostaje w przeglądarce.
function loadTaskOrder(): TaskOrder {
  try {
    return localStorage.getItem(ORDER_KEY) === 'losowo' ? 'losowo' : 'po-kolei'
  } catch {
    return 'po-kolei'
  }
}

export const taskOrder = ref<TaskOrder>(loadTaskOrder())

export function setTaskOrder(order: TaskOrder): void {
  taskOrder.value = order
  try {
    localStorage.setItem(ORDER_KEY, order)
  } catch {
    // Bez zapisu po odświeżeniu wraca kolejność po kolei.
  }
}

/**
 * Następne zadanie tematu; task jest null, gdy wszystkie są zrobione.
 * Po kolei: zadanie po `after`, bez niego pierwsze nierobione. Losowo: nierobione.
 * Z wybranymi filtrami tylko zadania z co najmniej jednego z nich, total i left też.
 */
export function nextInTopic(
  exam: string,
  topic: string,
  skipped: number[],
  filters: string[],
  order: TaskOrder,
  after: number | null,
): Promise<{ task: PracticeTask | null; left: number; total: number; filters: TopicFilter[] }> {
  const params = { skipped, filters, order, ...(after ? { after } : {}) }
  return request(`/topic/${exam}/${topic}/next${query(params)}`)
}

/** Wybrane zadanie, np. z listy zadań tematu. */
export function loadTask(id: number): Promise<PracticeTask> {
  return request(`/tasks/${id}`)
}

export interface TopicTask extends Pick<
  PracticeTask,
  'id' | 'source' | 'year' | 'formula' | 'number' | 'subnumber'
> {
  number_in_topic: number
  max_points: number
  /** Punkty z ostatniej próby; null, gdy uczeń jeszcze go nie robił. */
  points: number | null
  /** Dzień powrotu w powtórkach; null, gdy zadanie nie ma jeszcze karty. */
  due: string | null
  /** Kody filtrów tematu, do których należy zadanie. */
  filters: string[]
}

export interface TopicTasks {
  topic: { code: string; name: string; number: number }
  filters: TopicFilter[]
  tasks: TopicTask[]
}

/** Wybrane filtry w adresie strony, np. ?filtry=walec,stozek, żeby lista i ćwiczenie je dzieliły. */
export function filtersFromQuery(value: unknown): string[] {
  return typeof value === 'string' && value ? value.split(',') : []
}

export function filtersQuery(filters: string[]): { filtry?: string } {
  return filters.length ? { filtry: filters.join(',') } : {}
}

/** Wszystkie zadania tematu od najnowszego arkusza, z wynikiem ucznia i dniem powtórki. */
export function topicTasks(exam: string, topic: string): Promise<TopicTasks> {
  return request(`/topic/${exam}/${topic}/tasks`)
}

export interface NextReview {
  task: PracticeTask | null
  /** Wszystkie zadania ucznia w powtórkach tego egzaminu. */
  cards: number
  /** Nowe zadanie z tematu zaznaczonego przez korepetytora, poza dziennym limitem. */
  extra: boolean
  left_today: number
  limit: number
}

/** Bez more tylko powtórki na dziś w limicie; z more dalej zadania z najbliższym terminem. */
export function nextReview(
  exam: string,
  more: boolean,
  skipped: number[],
  topic?: string,
): Promise<NextReview> {
  return request(`/reviews/${exam}/next${query({ more, topic: topic ? [topic] : [], skipped })}`)
}

export function randomTask(
  exam: string,
  topics: string[],
  skipped: number[],
): Promise<{ task: PracticeTask | null; cards: number }> {
  return request(`/random/${exam}${query({ topics, skipped })}`)
}

/** Zamknięte wysyła zaznaczoną odpowiedź, otwarte wpisane wyniki końcowe. */
export function checkSolution(
  id: number,
  mode: PracticeMode,
  given: { answer: string } | { answers: string[] } | { gave_up: true },
  variant?: TaskVariant | null,
): Promise<Checked> {
  return request(`/tasks/${id}/solution`, { mode, ...given, ...withVariant(variant) })
}

export interface Graded extends Checked {
  /** Dwa, trzy zdania od AI: gdzie jest błąd albo czego zabrakło. */
  explanation: string
  /** Rozwiązanie ucznia tak, jak odczytało je AI. */
  reading: string
  /** Zapytanie do AI, do którego uczeń może dodać reakcję. */
  request_id: number
}

export type Feedback = 'zgadzam-sie' | 'nie-zgadzam-sie' | 'pomoglo' | 'nie-pomoglo'

export function sendFeedback(requestId: number, feedback: Feedback, comment = ''): Promise<null> {
  return request(`/ai-requests/${requestId}/feedback`, { feedback, comment })
}

/** Zdjęcie kartki albo obraz tablicy w base64, wysyłane do Konduktora. */
export interface Picture {
  image: string
  image_type: 'image/jpeg' | 'image/png'
}

/** Ocena rozwiązania przez AI. Z solutionId ocenia się złe rozwiązanie, które już jest
    zapisane, i zostaje najlepsza z ocen; bez niego (dowód) powstaje nowe rozwiązanie.
    strong: obraz czyta mocniejszy model. */
export function gradeSolution(
  id: number,
  mode: SolutionMode,
  answers: string[],
  picture: Picture,
  solutionId: number | null,
  variant?: TaskVariant | null,
  strong = false,
): Promise<Graded> {
  const body = { mode, answers, solution_id: solutionId, strong, ...picture, ...withVariant(variant) }
  return request(`/tasks/${id}/grade`, body)
}

/** Ostatnie zdjęcie tego rozwiązania jeszcze raz, przeczytane przez mocniejszy model. */
export function rereadPhoto(id: number, solutionId: number): Promise<Graded> {
  return request(`/tasks/${id}/grade`, { mode: 'arkusz', solution_id: solutionId, strong: true })
}

/** Dopóki uczeń czegoś nie napisał, zamiast oceny przychodzi pytanie Konduktora. */
export type ChatGrade = Graded | { question: string }

/** Rozwiązanie opisane na czacie: cała rozmowa od pierwszej wiadomości ucznia. Bez solutionId to
    jego ostateczna odpowiedź, a z nim droga do punktów po złym wyniku. */
export function gradeChat(
  id: number,
  mode: SolutionMode,
  messages: ChatMessage[],
  solutionId: number | null,
  variant?: TaskVariant | null,
): Promise<ChatGrade> {
  const body = { mode, messages, solution_id: solutionId, ...withVariant(variant) }
  return request(`/tasks/${id}/grade`, body)
}

/** Zdjęcie rozwiązania zamiast wpisanego wyniku: jedna próba, ocena od razu. */
export function sendPhotoAnswer(
  id: number,
  mode: PracticeMode,
  picture: Picture,
  variant?: TaskVariant | null,
): Promise<Graded> {
  return request(`/tasks/${id}/grade`, {
    mode,
    photo_answer: true,
    ...picture,
    ...withVariant(variant),
  })
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
}

// Odpowiedź AI przychodzi kawałkami jako zdarzenia SSE (delta, done, error) i trafia do onText;
// wynikiem jest numer zapytania do reakcji ucznia. EventSource nie wysyła POST-a, dlatego
// strumień czyta fetch.
async function readStream(
  url: string,
  body: object,
  onText: (text: string) => void,
): Promise<number> {
  const response = await sendTo(url, body)
  if (!response.ok || !response.body) throw await failure(response)
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n')
    // Zdarzenia rozdziela pusta linia; ostatni kawałek bufora może być jeszcze niepełny.
    const events = buffer.split('\n\n')
    buffer = events.pop()!
    for (const event of events) {
      const name = event.match(/^event: (.*)$/m)?.[1]
      const data = JSON.parse(event.match(/^data: (.*)$/m)?.[1] ?? 'null')
      if (name === 'delta') onText(data.text)
      if (name === 'done') return data.request_id
      if (name === 'error') throw new Rejected(response.status, [data.message])
    }
  }
  throw new Error('połączenie urwało się przed końcem odpowiedzi')
}

/** Pełne rozwiązanie od AI, dostępne dopiero po sprawdzeniu odpowiedzi. */
export function showAiSolution(
  id: number,
  onText: (text: string) => void,
  variant?: TaskVariant | null,
): Promise<number> {
  return readStream(`/api/practice/tasks/${id}/ai-solution`, withVariant(variant), onText)
}

/** Zadanie z arkusza ma numer, a zadanie przykładowe z teorii klucz, np.
    matura-podstawowa/funkcja-kwadratowa/nierownosci-kwadratowe/1. */
export type TaskRef = number | string

/** Rozmowa z Konduktorem: cała rozmowa, ostatnia wiadomość to nowe pytanie ucznia, czasem
    ze zdjęciem albo tablicą. strong: odpowiada mocniejszy model, który lepiej odczytuje obraz. */
export function askAboutTask(
  id: TaskRef,
  messages: ChatMessage[],
  checked: boolean,
  picture: Picture | null,
  strong: boolean,
  onText: (text: string) => void,
  variant?: TaskVariant | null,
  solutionId?: number | null,
): Promise<number> {
  const url = typeof id === 'number' ? `/api/practice/tasks/${id}` : `/api/theory/exercises/${id}`
  return readStream(
    `${url}/question`,
    {
      messages,
      checked,
      strong,
      ...picture,
      ...withVariant(variant),
      solution_id: solutionId ?? undefined,
    },
    onText,
  )
}

/** Jak serwer odczytał wpis, w LaTeX-u; null, gdy zapisu nie da się odczytać. Wtedy hint
 * mówi, co poprawić, jeśli serwer wie, np. przy przedziale od większej liczby. */
export function readAnswer(
  kind: ResultKind,
  text: string,
): Promise<{ latex: string | null; hint?: string | null }> {
  return request('/read', { kind, text })
}

// Zadanie ze strony demo, do zrobienia bez konta.
export function loadDemoTask(): Promise<PracticeTask> {
  return request('/demo')
}

export function checkDemoTask(answer: string): Promise<Checked> {
  return request('/demo/check', { answer })
}

/** after_exam: zadanie nie wróci przed maturą, bo uczeń będzie je wtedy jeszcze pamiętał. */
export function rateSolution(
  solutionId: number,
  rating: Rating,
): Promise<{ due: string; after_exam: boolean }> {
  return request(`/solutions/${solutionId}/rating`, { rating })
}

interface TopicProgressIn {
  total: number
  points: number
  done: number
  due: number
  recent: { attempts: number; correct: number }
  last_activity?: string
}

/** Postęp ucznia na mapie; null, gdy nikt nie jest zalogowany (wtedy mapa pokazuje przykład). */
export async function loadProgress(exam: string): Promise<MapProgress<string> | null> {
  try {
    const loaded = await request<{
      topics: Record<string, TopicProgressIn>
      last_station: string | null
    }>(`/progress/${exam}`)
    const topics = Object.fromEntries(
      Object.entries(loaded.topics).map(([code, { last_activity, ...topic }]) => [
        code,
        { ...topic, lastActivity: last_activity ? new Date(last_activity) : undefined },
      ]),
    )
    return { topics, lastStation: loaded.last_station ?? undefined }
  } catch (error) {
    if (error instanceof Rejected && error.status === 401) return null
    throw error
  }
}

// Polecenia, które CKE powtarza w każdym arkuszu („Dokończ zdanie. Wybierz…”). Stoją w treści
// osobną linią, zwykle między opisem a pytaniem.
const INSTRUCTION =
  /^(?:Dokończ zdanie|Oceń prawdziwość|Uzupełnij (?:zdani|poniższe|tabel)|Zapisz obliczenia|Przyporządkuj)[^\n]*$/m

/** Treść podzielona na zwykły tekst i formułki CKE, które ekran zadania pokazuje mniejsze. */
export function splitInstructions(content: string): { text: string; instruction: boolean }[] {
  const parts: { text: string; instruction: boolean }[] = []
  let rest = content
  for (let found = INSTRUCTION.exec(rest); found; found = INSTRUCTION.exec(rest)) {
    const before = rest.slice(0, found.index).trim()
    if (before) parts.push({ text: before, instruction: false })
    parts.push({ text: found[0], instruction: true })
    rest = rest.slice(found.index + found[0].length)
  }
  if (rest.trim()) parts.push({ text: rest.trim(), instruction: false })
  return parts
}

// Krótkie polecenie („Oblicz log₂ 32 + log₃ 9”) stoi na ekranie zadania dużym krojem. Liczą się
// znaki, które widać: polecenia LaTeX-a, nawiasy klamrowe i znaki $ nie zajmują miejsca.
const SHORT_CONTENT = 70

export function isShortContent(content: string): boolean {
  const visible = splitInstructions(content)
    .filter((part) => !part.instruction)
    .map((part) => part.text.replace(/\\[a-zA-Z]+|[{}$^_\\]/g, '').replace(/\s+/g, ' '))
    .join(' ')
    .trim()
  return visible.length <= SHORT_CONTENT
}

/** Np. „Maj 2024, zad. 9.1”. Arkusz starej formuły ma ten sam termin co nowej, więc dostaje dopisek. */
export function taskSource(
  task: Pick<PracticeTask, 'source' | 'year' | 'formula' | 'number' | 'subnumber'>,
): string {
  const number = task.subnumber ? `${task.number}.${task.subnumber}` : `${task.number}`
  const formula = task.formula === 2015 ? ', formuła 2015' : ''
  return `${task.source} ${task.year}${formula}, zad. ${number}`
}

// Przy P/F i dwóch wyborach odpowiedź ma znak na każde miejsce, a spacja to brak wyboru.
export function withTrueFalse(
  picked: string,
  count: number,
  index: number,
  mark: 'P' | 'F',
): string {
  const marks = picked.padEnd(count, ' ')
  return marks.slice(0, index) + mark + marks.slice(index + 1)
}

// W dwóch wyborach pierwsza litera to A albo B, druga C albo D, jak w dwóch zdaniach z E8.
export function withChoice(picked: string, format: AnswerFormat, label: string): string {
  if (format !== 'dwa-wybory') return label
  const pair = picked.padEnd(2, ' ')
  return 'AB'.includes(label) ? label + pair[1] : pair[0] + label
}

// Para w dobieraniu to zawsze litera i cyfra; nowy wybór zastępuje poprzedni z tej samej kolumny.
export function withMatching(picked: string, label: string): string {
  const letter = picked.replace(/\d/g, '')
  const digit = picked.replace(/\D/g, '')
  return /\d/.test(label) ? letter + label : label + digit
}

/** Np. „3.12”: numer tematu i pozycja zadania w temacie. */
export function taskNumber(topicNumber: number, numberInTopic: number): string {
  return `${topicNumber}.${numberInTopic}`
}
