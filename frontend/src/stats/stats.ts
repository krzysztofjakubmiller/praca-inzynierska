import { ref, watch, type InjectionKey, type Ref } from 'vue'
import type { Exam } from '@/config/exams'
import { TOPIC_MAPS } from '@/maps'
import { listGroups } from '@/maps/order'
import { effectiveness, topicState, type TopicState } from '@/maps/progress'
import type { Difficulty, LineColor, MapProgress, TopicMap } from '@/maps/types'
import { loadProgress } from '@/practice'
import { loadStats, profile } from '@/profile'
import { listSolvedSheets, sheetTitle, type SolvedSheet } from '@/sheets'
import { earnedBadges, type BadgeId } from '@/stats/badges'
import { TASK_FORMS, plural } from '@/utils/plural'

export interface LineStats {
  name: string
  color: LineColor
  total: number
  done: number
}

export interface WeakTopic {
  name: string
  difficulty: Difficulty
  /** Skuteczność ostatnich wariantów, od 0 do 1. */
  score: number
  attempts: number
}

export interface Sheet {
  name: string
  /** Nazwa do wąskich podpisów pod wykresem. */
  short: string
  /** Data w formacie RRRR-MM-DD. */
  date: string
  /** Wynik w procentach; bez wyniku arkusz jest dopiero zaplanowany. */
  percent?: number
}

/** Wszystko, co pokazują wykresy postępu jednego egzaminu. */
export interface ProgressStats {
  examId: Exam['id']
  /** Dzień, od którego liczą się wykresy, w formacie RRRR-MM-DD. */
  today: string
  /** Data matury w formacie RRRR-MM-DD. */
  examDate: string
  /** Zadania zrobione w kolejnych dniach, ostatni element to dziś. */
  days: number[]
  /** Skuteczność ostatnich zadań, od 0 do 1. */
  recentScore: number
  lines: LineStats[]
  states: Record<TopicState, number>
  weakest: WeakTopic[]
  /** Powtórki na kolejne dni, pierwszy element to dziś razem z zaległymi. */
  reviewsAhead: number[]
  overdue: number
  /** Arkusze po kolei, zrobione i zaplanowane, razem z próbną maturą. */
  sheets: Sheet[]
  /** Prognoza wyniku egzaminu jako przedział w procentach. */
  forecast?: { low: number; high: number }
  /** Czego brakuje do prognozy, gdy zadań jest za mało. */
  forecastMissing?: string
  /** Zdobyte odznaki. */
  badges: BadgeId[]
}

// Przesiadka liczy się raz, na pierwszej linii, tak jak jej karta w widoku listy, więc suma linii
// to liczba wszystkich zadań egzaminu.
export function lineStats(
  map: TopicMap,
  progress: MapProgress<string>,
  taskCounts: Readonly<Record<string, number>>,
): LineStats[] {
  return listGroups(map).map(({ line, stops }) => {
    const own = stops.filter((stop) => !stop.repeat).map((stop) => stop.id)
    return {
      name: line.name,
      color: line.color,
      total: own.reduce((sum, id) => sum + (taskCounts[id] ?? 0), 0),
      done: own.reduce((sum, id) => sum + (progress.topics[id]?.done ?? 0), 0),
    }
  })
}

export function topicStates(map: TopicMap, progress: MapProgress<string>) {
  const states: Record<TopicState, number> = { mastered: 0, learning: 0, weak: 0, untouched: 0 }
  for (const id of Object.keys(map.graph.stations)) states[topicState(progress.topics[id])] += 1
  return states
}

/** Tematy z najniższą skutecznością, tylko te z wynikiem; najsłabszy pierwszy. */
export function weakestTopics(
  map: TopicMap,
  progress: MapProgress<string>,
  count = 5,
): WeakTopic[] {
  return Object.entries(map.graph.stations)
    .flatMap(([id, station]) => {
      const topic = progress.topics[id]
      const score = effectiveness(topic)
      if (!topic || score === undefined) return []
      return [
        {
          name: station.shortName ?? station.name,
          difficulty: station.difficulty,
          score,
          attempts: topic.recent.attempts,
        },
      ]
    })
    .sort((a, b) => a.score - b.score)
    .slice(0, count)
}

/** Pełne dni między dwiema datami w formacie RRRR-MM-DD. */
export function daysBetween(from: string, to: string): number {
  return Math.round((Date.parse(to) - Date.parse(from)) / 86_400_000)
}

/** Dzień przesunięty o podaną liczbę dni, w formacie RRRR-MM-DD. */
export function shiftDay(day: string, days: number): string {
  return new Date(Date.parse(day) + days * 86_400_000).toISOString().slice(0, 10)
}

/** Dzisiejsza data w strefie ucznia, w formacie RRRR-MM-DD. */
export function localToday(now = new Date()): string {
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

/** Liczba dni nauki z rzędu, kończąca się dziś albo wczoraj (dziś można jeszcze dorobić). */
export function currentStreak(days: readonly number[]): number {
  let end = days.length - 1
  if (days[end] === 0) end -= 1
  let streak = 0
  while (end >= 0 && days[end]! > 0) {
    streak += 1
    end -= 1
  }
  return streak
}

export function longestStreak(days: readonly number[]): number {
  let longest = 0
  let run = 0
  for (const tasks of days) {
    run = tasks > 0 ? run + 1 : 0
    longest = Math.max(longest, run)
  }
  return longest
}

const MONTHS = ['sty', 'lut', 'mar', 'kwi', 'maj', 'cze', 'lip', 'sie', 'wrz', 'paź', 'lis', 'gru']
const MONTHS_LONG = [
  'stycznia',
  'lutego',
  'marca',
  'kwietnia',
  'maja',
  'czerwca',
  'lipca',
  'sierpnia',
  'września',
  'października',
  'listopada',
  'grudnia',
]

/** „5 maj” do wąskich podpisów pod wykresem. */
export function shortDate(day: string): string {
  const [, month, date] = day.split('-').map(Number)
  return `${date} ${MONTHS[month! - 1]}`
}

export function monthName(day: string): string {
  return MONTHS[Number(day.split('-')[1]) - 1]!
}

/** „5 maja 2027” do zdań. */
export function longDate(day: string): string {
  const [year, month, date] = day.split('-').map(Number)
  return `${date} ${MONTHS_LONG[month! - 1]} ${year}`
}

/** Oddany arkusz ucznia. */
export interface SheetScore extends Sheet {
  id: number
  percent: number
  seconds: number
}

/** Oddane arkusze od najstarszego; serwer podaje je od najnowszego. */
export function sheetScores(solved: readonly SolvedSheet[]): SheetScore[] {
  return solved
    .map((sheet) => ({
      id: sheet.id,
      name: sheetTitle(sheet),
      short: sheet.title ? 'Spraw.' : `${sheet.source} ${sheet.year % 100}`,
      date: localToday(new Date(sheet.finished_at)),
      percent: Math.round((100 * sheet.points) / sheet.max_points),
      seconds: sheet.used_seconds,
    }))
    .reverse()
}

const FORECAST_TASKS = 25
const FORECAST_SHARE = 0.5
// Tyle ostatnich zadań z tematu liczy backend, więc kolejne z niego nie przybliżają do prognozy.
const RECENT_TASKS = 20

/**
 * Prognoza: waga tematu na egzaminie razy skuteczność ucznia w tym temacie, zsumowane po tematach.
 * Dół zakłada, że tematy nieruszone dadzą 0 punktów, a góra, że pójdą tak jak średnio te już
 * robione. Margines 0,5/√n to największy błąd standardowy odsetka dobrych odpowiedzi z n zadań.
 */
export function examForecast(
  progress: MapProgress<string>,
): Pick<ProgressStats, 'forecast' | 'forecastMissing'> {
  let all = 0
  let tried = 0
  let earned = 0
  let tasks = 0
  let full = false
  for (const topic of Object.values(progress.topics)) {
    const points = topic?.points ?? 0
    const score = effectiveness(topic)
    all += points
    if (!topic || score === undefined) continue
    tried += points
    earned += points * score
    tasks += topic.recent.attempts
    if (topic.recent.attempts >= RECENT_TASKS) full = true
  }
  if (tasks < FORECAST_TASKS) {
    const left = FORECAST_TASKS - tasks
    const word = plural(left, TASK_FORMS)
    const where = full ? ' z innych tematów' : ''
    return { forecastMissing: `Zrób jeszcze ${left} ${word}${where}, żeby zobaczyć prognozę.` }
  }
  if (tried < all * FORECAST_SHARE) {
    // W dół, żeby 49,8% nie wyszło jako połowa, której według tego zdania brakuje.
    const share = Math.floor((100 * tried) / all)
    return {
      forecastMissing: `Zrób zadania z nowych tematów, żeby zobaczyć prognozę. Te, które już ćwiczysz, dają ${share}% punktów, a potrzeba co najmniej połowy.`,
    }
  }
  const margin = 0.5 / Math.sqrt(tasks)
  return {
    forecast: {
      low: Math.round(100 * Math.max(0, earned / all - margin)),
      high: Math.round(100 * Math.min(1, earned / tried + margin)),
    },
  }
}

// Wykresy liczą się z rozwiązań ucznia: dni nauki, powtórki i arkusze z backendu, a linie, tematy
// i prognoza z postępu na mapie.
async function loadStudentStats(examId: Exam['id']): Promise<ProgressStats | null> {
  const [loaded, progress, solved] = await Promise.all([
    loadStats(examId),
    loadProgress(examId),
    listSolvedSheets(examId),
  ])
  if (!progress) throw new Error('nie udało się wczytać postępu')
  if (loaded.recent_score === null) return null
  const map = TOPIC_MAPS.find((item) => item.examId === examId)!
  const taskCounts = Object.fromEntries(
    Object.entries(progress.topics).map(([id, topic]) => [id, topic?.total ?? 0]),
  )
  return {
    examId,
    today: loaded.today,
    examDate: profile.value!.exam_dates[examId],
    days: loaded.days,
    recentScore: loaded.recent_score,
    lines: lineStats(map, progress, taskCounts),
    states: topicStates(map, progress),
    weakest: weakestTopics(map, progress),
    reviewsAhead: loaded.reviews_ahead,
    overdue: loaded.overdue,
    sheets: sheetScores(solved),
    ...examForecast(progress),
    badges: earnedBadges(map, progress, loaded.overdue, loaded.badges),
  }
}

/**
 * Statystyki zalogowanego ucznia dla wybranego egzaminu. stats zostaje null, gdy uczeń nie zrobił
 * jeszcze żadnego zadania; loaded mówi, czy odpowiedź już przyszła, a offline, że serwer jej nie dał.
 */
export function useStudentStats(examId: () => Exam['id']) {
  const stats: Ref<ProgressStats | null> = ref(null)
  const loaded = ref(false)
  const offline = ref(false)
  async function load() {
    if (!profile.value) return
    const exam = examId()
    offline.value = false
    try {
      const found = await loadStudentStats(exam)
      if (exam !== examId()) return
      stats.value = found
      loaded.value = true
    } catch {
      if (exam !== examId()) return
      stats.value = null
      loaded.value = false
      offline.value = true
    }
  }
  watch([examId, () => profile.value?.exam_year], load, { immediate: true })
  return { stats, loaded, offline, load }
}

/**
 * Statystyki egzaminu, które konto pobiera raz dla pola z dniami do matury. Zakładka Profil
 * bierze je stąd, zamiast pytać backend drugi raz o to samo.
 */
export const ACCOUNT_STATS: InjectionKey<ReturnType<typeof useStudentStats>> =
  Symbol('statystyki konta')
