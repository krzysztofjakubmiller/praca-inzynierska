import { progressShare } from './progress'
import type { MapProgress, TopicMap } from './types'

export interface PlanMonth {
  /** Rok i miesiąc, np. 2027-01. */
  key: string
  /** Stacje do zrobienia po kolei; bez stacji miesiąc jest na powtórki. */
  stations: string[]
}

export interface StudyPlan {
  months: PlanMonth[]
  /** Mało czasu: stacje idą od tych, które dają najwięcej punktów, a nie w kolejności nauki. */
  hurry: boolean
}

// Końcówka miesiąca krótsza niż tyle dni nie dostaje własnych stacji.
const MIN_DAYS = 10
// Większa część punktów egzaminu w jednym miesiącu oznacza, że czasu jest mało.
const MAX_MONTH_SHARE = 0.6
// Mniejsza oznacza, że czasu jest dużo i nauka może się skończyć wcześniej.
const MIN_MONTH_SHARE = 1 / 8

interface Month {
  key: string
  /** Jaka część miesiąca została na naukę, od 0 do 1. */
  size: number
}

function monthsUntil(today: Date, exam: Date): Month[] {
  const months: Month[] = []
  let year = today.getFullYear()
  let month = today.getMonth()
  while (year * 12 + month <= exam.getFullYear() * 12 + exam.getMonth()) {
    const days = new Date(year, month + 1, 0).getDate()
    const first = months.length ? 1 : today.getDate()
    const last =
      month === exam.getMonth() && year === exam.getFullYear() ? exam.getDate() - 1 : days
    months.push({
      key: `${year}-${String(month + 1).padStart(2, '0')}`,
      size: Math.max(0, last - first + 1) / days,
    })
    month += 1
    if (month === 12) {
      month = 0
      year += 1
    }
  }
  return months
}

const sum = (numbers: number[]) => numbers.reduce((total, number) => total + number, 0)

/** Dzieli stacje po kolei tak, żeby punkty rozłożyły się na miesiące równo do ich długości. */
function split(stations: { id: string; left: number }[], months: Month[]): string[][] {
  const waiting = [...stations]
  return months.map(({ size }, index) => {
    const after = months.slice(index + 1)
    if (!after.length) return waiting.map((station) => station.id)
    const target =
      (sum(waiting.map((item) => item.left)) * size) / (size + sum(after.map((m) => m.size)))
    const taken: string[] = []
    let points = 0
    // Dla każdego następnego miesiąca musi zostać co najmniej jedna stacja.
    while (waiting.length > after.length) {
      const next = waiting[0]!
      // Stacja wchodzi, jeśli z nią miesiąc jest bliżej równego podziału niż bez niej.
      if (taken.length && points + next.left / 2 > target) break
      points += next.left
      taken.push(next.id)
      waiting.shift()
    }
    return taken
  })
}

/**
 * Rozkłada niezrobione stacje na miesiące do egzaminu, po równo punktami. Miesiąc egzaminu
 * i miesiąc przed nim zostają na powtórki, chyba że bez nich nauki byłoby za dużo naraz.
 * Zawsze liczy od dziś, więc zrobiona stacja wypada, a zaległa przechodzi dalej.
 */
export function studyPlan(
  map: TopicMap,
  progress: MapProgress<string>,
  today: Date,
  examDate: string,
): StudyPlan | undefined {
  const [year, month, day] = examDate.split('-').map(Number) as [number, number, number]
  const months = monthsUntil(today, new Date(year, month - 1, day))
  const lastDays =
    new Date(today.getFullYear(), today.getMonth() + 1, 0).getDate() - today.getDate() + 1
  if (months.length > 2 && lastDays < MIN_DAYS) months.shift()
  if (!months.length || !sum(months.map((item) => item.size))) return undefined

  const stations = map.graph.studyOrder.map((id) => {
    const topic = progress.topics[id]
    const points = topic?.points ?? topic?.total ?? 0
    return { id, points, left: points * (1 - progressShare(topic)) }
  })
  const all = sum(stations.map((station) => station.points))
  const waiting = stations.filter((station) => station.left > 0)
  if (!waiting.length) return undefined
  const left = sum(waiting.map((station) => station.left))

  const tooMuch = (count: number) =>
    left > MAX_MONTH_SHARE * all * sum(months.slice(0, count).map((item) => item.size))
  const normal = Math.max(0, months.length - 2)
  let count = normal
  while (count < months.length && tooMuch(count)) count += 1
  const hurry = count > normal
  if (hurry) waiting.sort((a, b) => b.points - a.points)
  else count = Math.min(count, Math.ceil(left / (MIN_MONTH_SHARE * all)))

  const parts = split(waiting, months.slice(0, Math.min(count, waiting.length)))
  return {
    months: months.map(({ key }, index) => ({ key, stations: parts[index] ?? [] })),
    hurry,
  }
}
