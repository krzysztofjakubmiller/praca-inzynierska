import type { Exam } from '@/config/exams'
import type { TopicMap } from '@/maps/types'
import { failure, sendTo, type PracticeTask } from '@/practice'

/** Punkty za cały egzamin. */
export const EXAM_POINTS: Record<Exam['id'], number> = {
  'matura-podstawowa': 50,
  'matura-rozszerzona': 50,
  e8: 30,
}

export interface TopicResult {
  topic: string
  result: 'dobrze' | 'zle' | 'nie-wiem'
  /** Poprawna odpowiedź. */
  answer: string
  /** Ile punktów daje temat średnio na całym egzaminie. */
  exam_points: number
}

async function call<T>(exam: string, body?: object): Promise<T> {
  const response = await sendTo(`/api/diagnostic/${exam}`, body)
  if (!response.ok) throw await failure(response)
  return response.json()
}

export const loadDiagnostic = (exam: string) => call<PracticeTask[]>(exam)

export const checkDiagnostic = (exam: string, answers: string[]) =>
  call<TopicResult[]>(exam, { answers })

/** Odpowiedzi po kolei, pusta to „Nie wiem”. Ich liczba mówi, na którym zadaniu jest uczeń. */
export interface SavedDiagnostic {
  answers: string[]
  /** Uczeń widział już wynik, więc mapa nie proponuje mu arkusza. */
  finished: boolean
}

const key = (exam: string) => `arkusz-diagnostyczny-${exam}`

// Arkusz działa bez konta, więc odpowiedzi trzyma przeglądarka. Gdy nie pozwala zapisywać,
// arkusz dalej da się rozwiązać, tylko bez powrotu do niego.
export function savedDiagnostic(exam: string): SavedDiagnostic {
  try {
    const saved = localStorage.getItem(key(exam))
    if (saved) return JSON.parse(saved)
  } catch {
    // Jak przy pierwszym wejściu.
  }
  return { answers: [], finished: false }
}

export function saveDiagnostic(exam: string, state: SavedDiagnostic) {
  try {
    localStorage.setItem(key(exam), JSON.stringify(state))
  } catch {
    // Bez zapisu.
  }
}

export function topicName(map: TopicMap, topic: string): string {
  const station = map.graph.stations[topic]!
  return station.shortName ?? station.name
}

/** Kolor linii, na której temat leży na mapie; stacja przesiadkowa bierze pierwszą z nich. */
export function lineColor(map: TopicMap, topic: string): string {
  const line = map.graph.lines.find((item) => item.stations.includes(topic))!
  return `var(--line-${line.color})`
}

/** Ile punktów egzaminu dają razem tematy, które nie wyszły. */
export function pointsToGain(results: TopicResult[]): number {
  const missed = results.filter((item) => item.result !== 'dobrze')
  return Math.round(missed.reduce((sum, item) => sum + item.exam_points, 0))
}

/** Od czego zacząć: pierwszy z nieudanych tematów, bo arkusz idzie od podstaw. */
export function firstStop(results: TopicResult[]): string | null {
  return results.find((item) => item.result !== 'dobrze')?.topic ?? null
}
