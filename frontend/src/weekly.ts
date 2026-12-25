import type { Homework } from '@/homework'
import { failure, sendTo } from '@/practice'
import type { SolvedSheet } from '@/sheets'

export interface WeekTopic {
  name: string
  tasks: number
  percent: number
}

/** Podsumowanie siedmiu dni nauki, takie samo dla rodzica i w danych konta u administratora. */
export interface WeekReport {
  first_day: string
  last_day: string
  /** Próba wysłana z panelu do administratora. */
  trial: boolean
  /** Zadania w kolejnych dniach, od first_day. */
  days: number[]
  tasks: number
  previous_tasks: number
  practised: WeekTopic[]
  to_practise: WeekTopic[]
  sheets: SolvedSheet[]
  homework: Pick<
    Homework,
    'kind' | 'title' | 'sheet' | 'due_at' | 'done' | 'total' | 'finished' | 'result'
  >[]
  summary: string
  tip: string
}

export interface WeeklySettings {
  /** false, dopóki wysyłka nie ruszyła na serwerze. */
  running: boolean
  enabled: boolean
  /** 0 to poniedziałek. */
  weekday: number
  email: string
  account_email: string
  /** true, gdy mail idzie na adres konta. */
  own_address: boolean
  /** Adres, który czeka na potwierdzenie. */
  new_email: string | null
}

async function request<T>(path: string, body?: object): Promise<T> {
  const response = await sendTo(`/api/weekly${path}`, body).catch(() => null)
  // Tę stronę czyta też rodzic, więc bez kodów i angielskich błędów przeglądarki.
  if (!response || response.status >= 500) {
    throw new Error('Serwer nie odpowiada. Spróbuj za chwilę.')
  }
  if (!response.ok) throw await failure(response)
  return response.status === 204 ? (undefined as T) : response.json()
}

export const weeklyApi = {
  settings: () => request<WeeklySettings>(''),
  save: (enabled: boolean, weekday: number) => request<WeeklySettings>('', { enabled, weekday }),
  changeEmail: (email: string) => request<WeeklySettings>('/email', { email }),
  confirm: (key: string) => request<{ email: string }>('/confirm', { key }),
  report: (key: string) => request<WeekReport>(`/reports/${encodeURIComponent(key)}`),
  turnOff: (key: string) => request<void>(`/reports/${encodeURIComponent(key)}/off`, {}),
}

/** Np. „20–26 grudnia” albo „28 grudnia–3 stycznia”. */
export function weekName(report: Pick<WeekReport, 'first_day' | 'last_day'>): string {
  const first = new Date(`${report.first_day}T00:00`)
  const last = new Date(`${report.last_day}T00:00`)
  const full = (date: Date) => date.toLocaleDateString('pl-PL', { day: 'numeric', month: 'long' })
  const start = first.getMonth() === last.getMonth() ? `${first.getDate()}` : full(first)
  return `${start}–${full(last)}`
}
