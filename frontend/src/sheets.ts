import { API_URL } from '@/access'
import type { Figures } from '@/figures'
import {
  failure,
  readAnswer,
  type AnswerFormat,
  type ChatMessage,
  type Checked,
  type Graded,
  type Picture,
  type PracticeTask,
  type TaskVariant,
} from '@/practice'

export interface SheetSummary {
  key: string
  title?: string
  source: string
  year: number
  month: number
  formula: number
  tasks: number
  points: number
  /** Punkty całego egzaminu; więcej niż points, gdy części zadań nie ma w bazie. */
  full_points: number
  /** Numer wariantu; null przy oryginale. */
  variant_number?: number | null
  /** Nazwa nadana przez ucznia; null przy domyślnej. */
  variant_name?: string | null
  /** Klucz arkusza, z którego jest wariant; null przy oryginale. */
  variant_of?: string | null
  /** Ile zadań arkusza ma w wariancie inne liczby. */
  variant_tasks?: number
  /** Ostatnie oddane podejście ucznia do tego arkusza. */
  last: { id: number; points: number } | null
}

/** Oddane podejście na liście rozwiązanych arkuszy. */
export interface SolvedSheet
  extends Pick<
    Sheet,
    'title' | 'source' | 'year' | 'month' | 'formula' | 'variant_number' | 'variant_name'
  > {
  id: number
  points: number
  max_points: number
  finished_at: string
  used_seconds: number
}

export interface Sheet {
  key: string
  title?: string
  source: string
  year: number
  month: number
  formula: number
  minutes: number
  points: number
  full_points: number
  /** Numery zadań wyciętych z arkusza. */
  missing: number[]
  variant_number?: number | null
  variant_name?: string | null
  /** studied: temat zaznaczony jako już przerabiany. */
  tasks: (PracticeTask & { studied: boolean })[]
}

export interface SheetResultTask {
  /** null przy zadaniu bez odpowiedzi: nie liczy się jako zrobione i wraca w ćwiczeniach. */
  solution_id: number | null
  task_id: number
  topic: string
  topic_name: string
  /** Temat zaznaczony uczniowi jako już przerabiany. */
  studied: boolean
  number: number
  subnumber: number | null
  answer_format: AnswerFormat
  content: string
  choices: Record<string, string> | null
  connector: string | null
  figures: Figures | null
  max_points: number
  /** Punkty programu albo konduktora. */
  points: number
  /** Czy points to ocena konduktora (zadanie otwarte ocenione ze zdjęcia). */
  tutor_graded: boolean
  /** Uczeń wysłał zdjęcie albo opisał rozwiązanie na czacie zamiast wpisania wyniku; to
      ostateczna odpowiedź. */
  photo: boolean
  chat: boolean
  /** Opis na czacie po złym wyniku, oceniany raz. */
  told: boolean
  can_reread: boolean
  /** Ręczne oceny zadania otwartego; w wyniku liczy się admin, potem uczeń, potem points. */
  student_points: number | null
  admin_points: number | null
  answer: string | null
  answers: string[] | null
  key: string
  /** Liczby wariantu; null przy oryginale. */
  variant: TaskVariant | null
  seconds: number
  /** Kiedy zapisano odpowiedź; null bez odpowiedzi. */
  solved_at: string | null
  plan_seconds: number
  /** Średni czas innych uczniów; pusty, dopóki zadania nie zrobiło dość osób. */
  average_seconds: number | null
  rating: string | null
  // Samo trafiło do powtórek jako trudne, bo zabrakło punktów, a uczeń go nie ocenił.
  in_reviews: boolean
}

export interface SheetResult {
  id: number
  exam: string
  key: string
  title?: string
  source: string
  year: number
  month: number
  formula: number
  minutes: number
  /** 0 przy wariancie, który uczeń już usunął. */
  variant_number?: number | null
  variant_name?: string | null
  finished_at: string
  used_seconds: number
  points: number
  max_points: number
  tasks: SheetResultTask[]
}

/** Odpowiedź ucznia na jedno zadanie arkusza i czas przy nim w sekundach. */
export interface SheetGiven {
  answer: string
  answers: string[]
  /** Czy serwer odczytał wpis w polu wyniku; nieodczytany wpis liczy się jak puste pole. */
  readable: (boolean | null)[]
  seconds: number
  /** Wynik zadania sprawdzonego przed oddaniem arkusza; od tej chwili odpowiedź się nie zmienia. */
  checked?: CheckedTask
}

/** Wyjaśnienie i odczyt są dopiero po ocenie konduktora. */
export type CheckedTask = Checked & Partial<Graded>

/**
 * Stan rozwiązywania trzymany w przeglądarce do oddania arkusza. Czasy to milisekundy
 * z Date.now(), więc zegar idzie dalej także przy zamkniętej karcie, jak na egzaminie.
 */
export interface SheetProgress {
  startedAt: number
  pausedSeconds: number
  pausedAt: number | null
  current: number
  /** Od kiedy liczy się czas bieżącego zadania. */
  enteredAt: number
  given: Record<number, SheetGiven>
  /** Podejście na serwerze, które powstaje przy pierwszym zapisie odpowiedzi. */
  attemptId?: number
  /** Kiedy ostatnio zapisano stan, czyli ostatnia zmiana odpowiedzi albo zadania. */
  savedAt?: number
}

/** Nieoddane podejście z serwera, razem z zadaniami bez odpowiedzi, przy których uczeń był. */
export interface UnfinishedAttempt {
  attempt_id: number
  started_at: string
  /** Kiedy ostatnio sprawdzono zadanie albo zapisano odpowiedzi. */
  last_at: string
  solutions: {
    task_id: number
    answer: string | null
    answers: string[] | null
    seconds: number
    /** null, dopóki uczeń nie sprawdził odpowiedzi; wtedy może ją jeszcze zmienić. */
    checked: CheckedTask | null
  }[]
}

const MONTHS = [
  'styczeń',
  'luty',
  'marzec',
  'kwiecień',
  'maj',
  'czerwiec',
  'lipiec',
  'sierpień',
  'wrzesień',
  'październik',
  'listopad',
  'grudzień',
]

/** Np. „Maj 2025” albo „Próbny grudzień 2024”: próbnych bywa kilka w roku. */
export function sheetTitle(
  sheet: Pick<
    Sheet,
    'source' | 'year' | 'month' | 'formula' | 'title' | 'variant_number' | 'variant_name'
  >,
): string {
  const month = sheet.source === 'Próbny' ? ` ${MONTHS[sheet.month - 1]}` : ''
  const formula = sheet.formula === 2015 ? ', formuła 2015' : ''
  const title = sheet.title ?? `${sheet.source}${month} ${sheet.year}${formula}`
  if (sheet.variant_number === 0) return `${title}, usunięty wariant`
  if (sheet.variant_name) return sheet.variant_name
  return sheet.variant_number ? `${title}, wariant ${sheet.variant_number}` : title
}

/** Klucz tak, jak pisze go CKE: przy zamkniętych litery po przecinku, np. „P, F, P”. */
export function keyText(task: { answer_format: AnswerFormat; key: string }): string {
  return task.answer_format === 'otwarte' ? task.key : task.key.split('').join(', ')
}

export function taskNumber(task: { number: number; subnumber: number | null }): string {
  return task.subnumber ? `${task.number}.${task.subnumber}` : `${task.number}`
}

/**
 * Numery do przeskakiwania między zadaniami, a między nimi numery wyciętych zadań bez indeksu.
 * Zadania przychodzą już w kolejności, a sortowanie w JS jest stabilne, więc 12.1 zostaje przed 12.2.
 */
export function sheetNumbers(sheet: {
  tasks: PracticeTask[]
  missing: number[]
}): { label: string; index: number | null }[] {
  const items = [
    ...sheet.tasks.map((task, index) => ({ number: task.number, label: taskNumber(task), index })),
    ...sheet.missing.map((number) => ({ number, label: `${number}`, index: null })),
  ]
  return items.sort((a, b) => a.number - b.number).map(({ label, index }) => ({ label, index }))
}

export interface TopicScore {
  name: string
  points: number
  max_points: number
}

export interface ScoreGroup {
  title: string
  points: number
  max_points: number
  topics: TopicScore[]
}

export function finalPoints(task: SheetResultTask): number {
  return task.admin_points ?? task.student_points ?? task.points
}

// Najsłabsze tematy na górze, bo od nich warto zacząć naukę po arkuszu.
export function topicScores(tasks: SheetResultTask[]): TopicScore[] {
  const scores = new Map<string, TopicScore>()
  for (const task of tasks) {
    const score = scores.get(task.topic) ?? { name: task.topic_name, points: 0, max_points: 0 }
    score.points += finalPoints(task)
    score.max_points += task.max_points
    scores.set(task.topic, score)
  }
  return [...scores.values()].sort((a, b) => a.points / a.max_points - b.points / b.max_points)
}

/** Wynik w tematach: osobno przerabiane i nieprzerabiane, gdy są obie grupy, inaczej razem. */
export function scoreGroups(tasks: SheetResultTask[]): ScoreGroup[] {
  const studied = tasks.filter((task) => task.studied)
  const other = tasks.filter((task) => !task.studied)
  const parts: [string, SheetResultTask[]][] =
    studied.length && other.length
      ? [
          ['Tematy już przerabiane', studied],
          ['Tematy jeszcze nieprzerabiane', other],
        ]
      : [['Wynik w tematach', tasks]]
  return parts.map(([title, part]) => ({
    title,
    points: part.reduce((sum, task) => sum + finalPoints(task), 0),
    max_points: part.reduce((sum, task) => sum + task.max_points, 0),
    topics: topicScores(part),
  }))
}

/** 75 → „1:15”, 3725 → „1:02:05”. */
export function formatTime(seconds: number): string {
  const whole = Math.max(Math.round(seconds), 0)
  const hours = Math.floor(whole / 3600)
  const minutes = Math.floor((whole % 3600) / 60)
  const rest = String(whole % 60).padStart(2, '0')
  return hours ? `${hours}:${String(minutes).padStart(2, '0')}:${rest}` : `${minutes}:${rest}`
}

export function emptyGiven(task: PracticeTask): SheetGiven {
  const fields = task.results?.length ?? 0
  return {
    answer: '',
    answers: Array(fields).fill(''),
    readable: Array(fields).fill(null),
    seconds: 0,
  }
}

export function startProgress(tasks: PracticeTask[], now: number): SheetProgress {
  return {
    startedAt: now,
    pausedSeconds: 0,
    pausedAt: null,
    current: 0,
    enteredAt: now,
    given: Object.fromEntries(tasks.map((task) => [task.id, emptyGiven(task)])),
  }
}

export function elapsedSeconds(progress: SheetProgress, now: number): number {
  return ((progress.pausedAt ?? now) - progress.startedAt) / 1000 - progress.pausedSeconds
}

// Czas od wejścia do zadania trafia do tego zadania. Wołane przy przejściu do innego zadania,
// przy pauzie i przy oddaniu arkusza.
function closeTask(progress: SheetProgress, tasks: PracticeTask[], now: number) {
  if (progress.pausedAt !== null) return
  // Zegar urządzenia cofnięty w trakcie arkusza dałby ujemny czas, a serwer takiego nie przyjmuje.
  progress.given[tasks[progress.current]!.id]!.seconds += Math.max(now - progress.enteredAt, 0) / 1000
  progress.enteredAt = now
}

export function openTask(
  progress: SheetProgress,
  tasks: PracticeTask[],
  index: number,
  now: number,
) {
  closeTask(progress, tasks, now)
  progress.current = index
}

export function pause(progress: SheetProgress, tasks: PracticeTask[], now: number) {
  closeTask(progress, tasks, now)
  progress.pausedAt = now
}

export function resume(progress: SheetProgress, now: number) {
  if (progress.pausedAt === null) return
  progress.pausedSeconds += (now - progress.pausedAt) / 1000
  progress.pausedAt = null
  progress.enteredAt = now
}

/**
 * Zatrzymuje zegar wstecz, w chwili ostatniego śladu ucznia, żeby zostawiony arkusz nie nabił
 * godzin. Nie wcześniej niż wejście do zadania, bo jego czas wyszedłby ujemny.
 */
export function pauseAt(progress: SheetProgress, tasks: PracticeTask[], at: number) {
  pause(progress, tasks, Math.max(at, progress.enteredAt))
}

/** Wznawia zegar tak, jakby go nie zatrzymano: uczeń w tym czasie liczył na kartce. */
export function countPause(progress: SheetProgress) {
  progress.pausedAt = null
}

/**
 * Postęp odtworzony z serwera, z zegarem zatrzymanym w chwili ostatniego zapisu. Czasem arkusza
 * jest suma czasów zadań, więc przerwy się nie liczą.
 */
export function restoreProgress(
  tasks: PracticeTask[],
  attempt: UnfinishedAttempt,
): SheetProgress {
  const progress = startProgress(tasks, Date.parse(attempt.started_at))
  progress.attemptId = attempt.attempt_id
  progress.pausedAt = Date.parse(attempt.last_at)
  const solving = attempt.solutions.reduce((sum, solution) => sum + solution.seconds, 0)
  progress.pausedSeconds = (progress.pausedAt - progress.startedAt) / 1000 - solving
  for (const solution of attempt.solutions) {
    const answers = solution.answers ?? []
    progress.given[solution.task_id] = {
      answer: solution.answer ?? '',
      answers,
      readable: answers.map((answer) => (answer ? true : null)),
      seconds: solution.seconds,
      checked: solution.checked ?? undefined,
    }
  }
  const next = tasks.findIndex((task) => !isDone(task, progress.given[task.id]!))
  progress.current = Math.max(next, 0)
  return progress
}

/**
 * Zadanie poprawione po rozpoczęciu arkusza może mieć inną liczbę wyników. Stare wpisy do niego nie
 * pasują i serwer odrzuciłby przez nie cały arkusz, więc przepadają tylko one.
 */
export function dropOutdated(tasks: PracticeTask[], progress: SheetProgress) {
  for (const task of tasks) {
    const { answers, checked, seconds } = progress.given[task.id]!
    if (checked || answers.length === (task.results?.length ?? 0)) continue
    progress.given[task.id] = { ...emptyGiven(task), seconds }
  }
}

/**
 * Odczytuje wpisy, których pole nie zdążyło odczytać, bo uczeń od razu przeszedł dalej. Bez odczytu
 * wpis nie idzie na serwer.
 */
export async function readTyped(tasks: PracticeTask[], progress: SheetProgress) {
  for (const task of tasks) {
    if (progress.given[task.id]!.checked) continue
    for (const [index, { kind }] of (task.results ?? []).entries()) {
      const { answers, readable } = progress.given[task.id]!
      const text = answers[index]!
      if (!text.trim() || readable[index] !== null) continue
      const { latex } = await readAnswer(kind, text)
      // Uczeń mógł w tym czasie zmienić wpis.
      const given = progress.given[task.id]!
      if (given.answers[index] === text) given.readable[index] = latex !== null
    }
  }
}

/** Dowodu nie wpisuje się w arkuszu, więc liczy się jako zrobiony, gdy uczeń przy nim był. */
export function isAnswered(task: PracticeTask, given: SheetGiven): boolean {
  if (given.checked) return true
  switch (task.answer_format) {
    case 'wielokrotny-wybor':
      return given.answer !== ''
    case 'prawda-falsz':
      return (
        given.answer.length === Object.keys(task.choices ?? {}).length &&
        !given.answer.includes(' ')
      )
    case 'dwa-wybory':
      return given.answer.length === 2 && !given.answer.includes(' ')
    case 'dobieranie':
      return /\D/.test(given.answer) && /\d/.test(given.answer)
    case 'otwarte':
      return task.results?.length
        ? given.answers.some((answer) => answer.trim() !== '')
        : given.seconds > 0
  }
}

/** Zadanie zrobione do wskaźników: z odpowiedzią, także niesprawdzoną. Dowód dopiero po oddaniu
    konduktorowi, bo po samym wejściu w niego nic nie wiadomo. */
function isDone(task: PracticeTask, given: SheetGiven): boolean {
  if (task.answer_format === 'otwarte' && !task.results?.length) return !!given.checked
  return isAnswered(task, given)
}

/**
 * O ile sekund uczeń wyprzedza plan (ujemne: spóźnia się). Plan to czas egzaminu rozłożony na
 * zadania według punktów, a liczą się zadania, które uczeń już zrobił.
 */
export function planLead(sheet: Sheet, progress: SheetProgress, now: number): number {
  const perPoint = (sheet.minutes * 60) / sheet.points
  const planned = sheet.tasks
    .filter((task) => isDone(task, progress.given[task.id]!))
    .reduce((sum, task) => sum + task.max_points * perPoint, 0)
  return planned - elapsedSeconds(progress, now)
}

function answerBody(task: PracticeTask, given: SheetGiven) {
  return {
    task_id: task.id,
    seconds: Math.round(given.seconds),
    ...(task.answer_format === 'otwarte'
      ? { answers: given.answers.map((answer, i) => (given.readable[i] ? answer.trim() : '')) }
      : { answer: given.answer }),
  }
}

export function doneCount(tasks: PracticeTask[], progress: SheetProgress): number {
  return tasks.filter((task) => isDone(task, progress.given[task.id]!)).length
}

export function handInBody(sheet: Sheet, progress: SheetProgress, now: number) {
  closeTask(progress, sheet.tasks, now)
  return {
    attempt_id: progress.attemptId,
    started_at: new Date(progress.startedAt).toISOString(),
    // Przerwa wychodzi ujemna, gdy uczeń kończy na urządzeniu, którego zegar się spóźnia.
    paused_seconds: Math.max(Math.round(progress.pausedSeconds), 0),
    answers: sheet.tasks.map((task) => answerBody(task, progress.given[task.id]!)),
  }
}

/** Czy wpisaną odpowiedź da się sprawdzić. Przy kilku wynikach wystarczy jeden, ale każdy
    wpis musi być czytelny, bo próba jest jedna. Dowód nie ma pola na odpowiedź, tylko zdjęcie. */
export function canCheck(task: PracticeTask, given: SheetGiven): boolean {
  if (task.answer_format !== 'otwarte') return isAnswered(task, given)
  return (
    given.readable.includes(true) &&
    given.answers.every((answer, i) => !answer.trim() || given.readable[i] === true)
  )
}

/** Wynik sprawdzonego zadania; null przed sprawdzeniem i przy dowodzie, który czeka na ocenę. */
export function checkedResult(
  task: PracticeTask,
  given: SheetGiven,
): 'right' | 'partial' | 'wrong' | null {
  const checked = given.checked
  const waits = task.answer_format === 'otwarte' && !task.results?.length && !checked?.explanation
  if (!checked || waits) return null
  if (checked.points === checked.max_points) return 'right'
  return checked.points > 0 ? 'partial' : 'wrong'
}

function sum(values: number[]): number {
  return values.reduce((total, value) => total + value, 0)
}

/** Punkty do wskaźników w trakcie arkusza: za zrobione zadania, a w sprawdzonych ile było do
    zdobycia i ile z nich uczeń ma. Dowód bez oceny do sprawdzonych jeszcze się nie liczy. */
export function liveScore(sheet: Sheet, progress: SheetProgress) {
  const done = sheet.tasks.filter((task) => isDone(task, progress.given[task.id]!))
  const graded = sheet.tasks.filter((task) => checkedResult(task, progress.given[task.id]!))
  return {
    done: sum(done.map((task) => task.max_points)),
    graded: sum(graded.map((task) => task.max_points)),
    points: sum(graded.map((task) => progress.given[task.id]!.checked!.points)),
  }
}

/** O ile procent uczeń jest szybszy od planu, na minusie wolniejszy: czas zaplanowany na zrobione
    punkty przez czas, który upłynął. */
export function pacePercent(sheet: Sheet, done: number, elapsed: number): number {
  return Math.round(((done * sheet.minutes * 60) / sheet.points / elapsed) * 100) - 100
}

export function formatPace(percent: number): string {
  // Po pierwszych sekundach arkusza tempo wychodzi w tysiącach procent i nic nie mówi.
  if (percent > 900) return '>900%'
  if (percent < 0) return `−${-percent}%`
  return percent ? `+${percent}%` : '0%'
}

/** Sprawdza jedno zadanie i zapamiętuje wynik w postępie arkusza. Zdjęcie albo opis z czatu idzie
    zamiast wpisanego wyniku; po opisie zamiast wyniku może przyjść pytanie Konduktora. */
export async function checkTask(
  exam: string,
  key: string,
  tasks: PracticeTask[],
  progress: SheetProgress,
  now: number,
  sent?: Picture | { messages: ChatMessage[] },
): Promise<CheckedTask | { question: string }> {
  const task = tasks[progress.current]!
  closeTask(progress, tasks, now)
  const reply = await request<(CheckedTask & { attempt_id: number }) | { question: string }>(
    `/${exam}/${key}/sprawdz`,
    {
      method: 'POST',
      body: {
        attempt_id: progress.attemptId,
        started_at: new Date(progress.startedAt).toISOString(),
        answer: answerBody(task, progress.given[task.id]!),
        ...sent,
      },
    },
  )
  if ('question' in reply) return reply
  const { attempt_id, ...checked } = reply
  progress.attemptId = attempt_id
  progress.given[task.id]!.checked = checked
  return checked
}

function storageKey(exam: string, key: string): string {
  return `arkusz:${exam}:${key}`
}

export function loadProgress(exam: string, key: string): SheetProgress | null {
  const saved = localStorage.getItem(storageKey(exam, key))
  return saved ? (JSON.parse(saved) as SheetProgress) : null
}

export function saveProgress(exam: string, key: string, progress: SheetProgress) {
  localStorage.setItem(storageKey(exam, key), JSON.stringify({ ...progress, savedAt: Date.now() }))
}

export function dropProgress(exam: string, key: string) {
  localStorage.removeItem(storageKey(exam, key))
}

export function dropAllProgress() {
  for (const key of Object.keys(localStorage)) {
    if (key.startsWith('arkusz:')) localStorage.removeItem(key)
  }
}

// Bez send to zwykłe GET.
async function request<T>(
  path: string,
  send?: { method: 'POST' | 'PUT' | 'DELETE'; body?: object; keepalive?: boolean },
): Promise<T> {
  const response = await fetch(`${API_URL}/api/sheets${path}`, {
    ...(send && { ...send, body: JSON.stringify(send.body) }),
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
  })
  if (!response.ok) throw await failure(response)
  // Usunięcie nie ma treści odpowiedzi.
  return (response.status === 204 ? undefined : await response.json()) as T
}

/** Losuje i zapisuje nowy wariant arkusza. */
export function addVariant(exam: string, key: string): Promise<{ key: string }> {
  return request(`/${exam}/${key}/warianty`, { method: 'POST' })
}

/** Pusta nazwa przywraca domyślną. */
export function renameVariant(exam: string, key: string, name: string): Promise<void> {
  return request(`/${exam}/${key}/nazwa`, { method: 'PUT', body: { name } })
}

export function removeVariant(exam: string, key: string): Promise<void> {
  return request(`/${exam}/${key}`, { method: 'DELETE' })
}

export function listSheets(exam: string): Promise<SheetSummary[]> {
  return request(`/${exam}`)
}

export function listCheckSheets(exam: string): Promise<SheetSummary[]> {
  return request(`/${exam}/sprawdzajace`)
}

export function listSolvedSheets(exam: string): Promise<SolvedSheet[]> {
  return request(`/${exam}/rozwiazane`)
}

/** Lista, do której wraca arkusz. Własny tytuł mają tylko arkusze sprawdzające. */
export function sheetsPage(exam: string, sheet: Sheet | null) {
  return { name: sheet?.title ? 'check-sheets' : 'sheets', params: { exam } }
}

export function loadSheet(exam: string, key: string): Promise<Sheet> {
  return request(`/${exam}/${key}`)
}

export function loadUnfinished(exam: string, key: string): Promise<UnfinishedAttempt | null> {
  return request(`/${exam}/${key}/rozpoczete`)
}

/** Zapisuje na serwerze odpowiedzi z arkusza w trakcie, także niesprawdzone. */
export async function saveAnswers(
  exam: string,
  key: string,
  sheet: Sheet,
  progress: SheetProgress,
  now: number,
) {
  // Przy pustym arkuszu nie ma czego zapisywać, chyba że uczeń skasował jedyną odpowiedź.
  if (!progress.attemptId && !doneCount(sheet.tasks, progress)) return
  const { attempt_id } = await request<{ attempt_id: number }>(`/${exam}/${key}/odpowiedzi`, {
    method: 'PUT',
    body: handInBody(sheet, progress, now),
    // Zapis przy zamykaniu strony musi dojść do serwera, choć strony już nie ma.
    keepalive: true,
  })
  progress.attemptId = attempt_id
}

export function handIn(
  exam: string,
  key: string,
  body: ReturnType<typeof handInBody>,
): Promise<{ id: number }> {
  return request(`/${exam}/${key}`, { method: 'POST', body })
}

export function loadResult(id: number): Promise<SheetResult> {
  return request(`/attempts/${id}`)
}

/** Ocena ucznia przy zadaniu otwartym; null ją usuwa. */
export function saveStudentPoints(
  attemptId: number,
  taskId: number,
  points: number | null,
): Promise<SheetResult> {
  return request(`/attempts/${attemptId}/tasks/${taskId}/points`, {
    method: 'PUT',
    body: { points },
  })
}
