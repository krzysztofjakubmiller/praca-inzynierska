import type { RouteLocationRaw } from 'vue-router'
import { TOPIC_MAPS } from '@/maps'
import { failure, sendTo } from '@/practice'
import { sheetTitle, type SheetSummary } from '@/sheets'
import { plural, TASK_FORMS } from '@/utils/plural'

export type HomeworkKind = 'notatka' | 'temat' | 'zadania' | 'arkusz'

export const KIND_NAMES: Record<HomeworkKind, string> = {
  notatka: 'Notatka',
  temat: 'Temat',
  zadania: 'Wybrane zadania',
  arkusz: 'Arkusz',
}

export interface Homework {
  id: number
  exam: string
  kind: HomeworkKind
  /** Notatka: „temat/nazwa”, temat i zadania: kod tematu, arkusz: klucz arkusza. */
  item_key: string
  /** Temat zadany w całości, a nie wybrana liczba zadań. */
  whole_topic: boolean
  message: string | null
  /** Ostatni dzień na zrobienie pracy, np. „2027-01-05”. */
  due_at: string | null
  created_at: string
  /** false, gdy zadanej rzeczy nie ma już w aplikacji. */
  available: boolean
  /** Nazwa notatki albo tematu; arkusz nazywa się na podstawie sheet. */
  title: string | null
  sheet: SheetSummary | null
  tasks: { id: number; number: string; done: boolean; correct: boolean }[]
  done: number
  /** null także u ucznia przy nieoddanym arkuszu, żeby nie zdradzać wyniku. */
  correct: number | null
  total: number | null
  finished: boolean
  /** Oddane podejście do arkusza. */
  result: { id: number; points: number; max_points: number } | null
}

export interface NewHomework {
  exam: string
  kind: HomeworkKind
  item_key: string
  /** Przy temacie null oznacza cały temat. */
  task_count: number | null
  task_ids: number[]
  message: string
  due_at: string | null
}

export const WEEKDAYS = [
  'poniedziałek',
  'wtorek',
  'środa',
  'czwartek',
  'piątek',
  'sobota',
  'niedziela',
]

export interface Choice {
  key: string
  name: string
}

/** Tematy egzaminu do listy wyboru, alfabetycznie. */
export function topicChoices(exam: string): Choice[] {
  const { stations } = TOPIC_MAPS.find((map) => map.examId === exam)!.graph
  return Object.entries(stations)
    .map(([key, station]) => ({ key, name: station!.name }))
    .sort((a, b) => a.name.localeCompare(b.name, 'pl'))
}

/** Uczeń otworzył listę, więc kropka przy „Praca domowa” znika, także na innych urządzeniach. */
export async function markHomeworkSeen(): Promise<void> {
  const response = await sendTo('/api/homework/seen', {})
  if (!response.ok) throw await failure(response)
}

export async function loadHomework(): Promise<Homework[]> {
  const response = await sendTo('/api/homework')
  if (!response.ok) throw await failure(response)
  return response.json()
}

/** Pierwsze zajęcia po dzisiejszym dniu albo te o weeks tygodni później. Dzisiejsze nie liczą się,
    bo pracę zadaje się w trakcie zajęć. weekday: 0 to poniedziałek. */
export function nextLesson(weekday: number, now: Date, weeks = 0): Date {
  // W JS tydzień zaczyna się od niedzieli. Wychodzi od 1 (jutro) do 7 (ten sam dzień za tydzień).
  const days = ((weekday + 1 - now.getDay() + 6) % 7) + 1
  return new Date(now.getFullYear(), now.getMonth(), now.getDate() + days + 7 * weeks)
}

/** Dzień w zapisie pola daty i serwera, np. „2027-01-05”. */
export function fieldValue(date: Date): string {
  const two = (value: number) => `${value}`.padStart(2, '0')
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`
}

// Bez godziny w zapisie JS przyjąłby północ w Londynie, a nie u ucznia.
function localDay(day: string): Date {
  return new Date(`${day}T00:00`)
}

/** Np. „piątek, 8 stycznia”. */
export function dayText(day: Date | string): string {
  const date = typeof day === 'string' ? localDay(day) : day
  return date.toLocaleDateString('pl-PL', { weekday: 'long', day: 'numeric', month: 'long' })
}

function daysLeft(day: string, now: Date): number {
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  // Doba ze zmianą czasu ma 23 albo 25 godzin, stąd zaokrąglenie.
  return Math.round((localDay(day).getTime() - today.getTime()) / 86_400_000)
}

export function isOverdue(work: Homework, now: Date): boolean {
  return !work.finished && !!work.due_at && daysLeft(work.due_at, now) < 0
}

export function deadlineText(work: Homework, now: Date): string {
  if (work.finished || !work.due_at) return ''
  const days = daysLeft(work.due_at, now)
  if (days === 0) return 'Na dziś'
  if (days === 1) return 'Na jutro'
  const count = `${Math.abs(days)} ${plural(Math.abs(days), ['dzień', 'dni', 'dni'])}`
  return days > 0 ? `Zostało: ${count}` : `Po terminie: ${count}`
}

export function homeworkTitle(work: Pick<Homework, 'sheet' | 'title'>): string {
  if (work.sheet) return sheetTitle(work.sheet)
  return work.title ?? 'Tego nie ma już w aplikacji'
}

export function progressText(work: Homework): string {
  if (!work.available) return ''
  if (work.kind === 'arkusz') {
    if (work.result) {
      const { points, max_points } = work.result
      return `Wynik: ${points} z ${max_points} pkt (${Math.round((100 * points) / max_points)}%)`
    }
    if (!work.done) return 'Jeszcze nieoddany'
  }
  const total = work.total!
  if (work.kind === 'notatka') {
    return `${work.done} z ${total} ${plural(total, ['ćwiczenia', 'ćwiczeń', 'ćwiczeń'])}`
  }
  // W temacie można zrobić więcej, niż było zadane.
  const tasks =
    work.done > total
      ? `${work.done} ${plural(work.done, TASK_FORMS)}`
      : `${work.done} z ${total} ${total === 1 ? 'zadania' : 'zadań'}`
  const text = work.done && work.correct !== null ? `${tasks}, ${work.correct} dobrze` : tasks
  return work.kind === 'arkusz' ? `W trakcie: ${text}` : text
}

/** Dokąd prowadzi praca; wybrane zadania mają osobne linki, więc tu jest pierwsze niezrobione. */
export function homeworkLink(work: Homework): RouteLocationRaw | null {
  const { exam, item_key } = work
  if (!work.available) return null
  if (work.kind === 'notatka') {
    const [topic, note] = item_key.split('/')
    return { name: 'theory-note', params: { exam, topic, note } }
  }
  if (work.kind === 'temat') return { name: 'practice-topic', params: { exam, topic: item_key } }
  if (work.kind === 'arkusz') {
    return work.result
      ? { name: 'sheet-result', params: { exam, id: work.result.id } }
      : { name: 'sheet', params: { exam, sheetKey: item_key } }
  }
  const next = work.tasks.find((task) => !task.done)
  return next ? taskLink(work, next.id) : null
}

export function taskLink(work: Homework, taskId: number): RouteLocationRaw {
  return { name: 'practice-task', params: { exam: work.exam, topic: work.item_key, taskId } }
}
