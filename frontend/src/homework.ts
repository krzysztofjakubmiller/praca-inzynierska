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
  due_at: string | null
  created_at: string
  /** false, gdy zadanej rzeczy nie ma już w aplikacji. */
  available: boolean
  /** Nazwa notatki albo tematu; arkusz nazywa się na podstawie sheet. */
  title: string | null
  sheet: SheetSummary | null
  tasks: { id: number; number: string; done: boolean; correct: boolean }[]
  done: number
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

/** Stały termin zajęć w tygodniu; 0 to poniedziałek. */
export interface Lesson {
  weekday: number
  time: string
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

/** Pierwsze zajęcia po dzisiejszym dniu albo te o weeks tygodni później. Dzisiejsze nie liczą się
    o żadnej godzinie, bo pracę zadaje się w trakcie zajęć, także przełożonych na wcześniej. */
export function nextLesson(lesson: Lesson, now: Date, weeks = 0): Date {
  const [hours, minutes] = lesson.time.split(':').map(Number) as [number, number]
  // W JS tydzień zaczyna się od niedzieli. Wychodzi od 1 (jutro) do 7 (ten sam dzień za tydzień).
  const days = ((lesson.weekday + 1 - now.getDay() + 6) % 7) + 1
  const day = now.getDate() + days + 7 * weeks
  return new Date(now.getFullYear(), now.getMonth(), day, hours, minutes)
}

/** Wartość pola datetime-local, które nie zna stref czasowych. */
export function fieldValue(date: Date): string {
  const two = (value: number) => `${value}`.padStart(2, '0')
  const day = `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`
  return `${day}T${two(date.getHours())}:${two(date.getMinutes())}`
}

/** Np. „2 dni 5 godz.”, a na ostatnią dobę „5 godz. 12 min”. */
export function duration(milliseconds: number): string {
  const minutes = Math.floor(milliseconds / 60000)
  const hours = Math.floor(minutes / 60)
  const days = Math.floor(hours / 24)
  if (days) {
    const text = `${days} ${plural(days, ['dzień', 'dni', 'dni'])}`
    return hours % 24 ? `${text} ${hours % 24} godz.` : text
  }
  if (hours) return `${hours} godz. ${minutes % 60} min`
  return minutes ? `${minutes} min` : 'mniej niż minuta'
}

export function isOverdue(work: Homework, now: Date): boolean {
  return !work.finished && !!work.due_at && new Date(work.due_at) <= now
}

export function deadlineText(work: Homework, now: Date): string {
  if (work.finished || !work.due_at) return ''
  const left = new Date(work.due_at).getTime() - now.getTime()
  return left > 0 ? `Zostało: ${duration(left)}` : `Po terminie: ${duration(-left)}`
}

export function homeworkTitle(work: Homework): string {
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
  const text = work.done ? `${tasks}, ${work.correct} dobrze` : tasks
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
