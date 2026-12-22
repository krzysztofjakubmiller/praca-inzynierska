import type { Exam } from '@/config/exams'
import type { TopicMap } from '@/maps/types'
import { failure, sendTo, type PracticeTask } from '@/practice'

/** Egzaminy, które mają już arkusz diagnostyczny, i punkty za cały egzamin. */
export const EXAM_POINTS: Partial<Record<Exam['id'], number>> = { 'matura-podstawowa': 50 }

export const hasDiagnostic = (exam: Exam['id']) => exam in EXAM_POINTS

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

export interface Summary {
  good: string
  wrong: string
  unknown: string
  /** Ile punktów egzaminu dają razem tematy, które nie wyszły. */
  points: number
  /** Od czego zacząć: pierwszy z nieudanych tematów w kolejności mapy. */
  start: { id: string; name: string } | null
}

export function topicName(map: TopicMap, topic: string): string {
  const station = map.graph.stations[topic]!
  return station.shortName ?? station.name
}

export function summary(results: TopicResult[], map: TopicMap): Summary {
  // Nazwy stoją w środku zdania, więc małą literą, np. „równania i nierówności”.
  const nameOf = (topic: string) => topicName(map, topic).toLowerCase()
  const names = (result: TopicResult['result']) =>
    results
      .filter((item) => item.result === result)
      .map((item) => nameOf(item.topic))
      .join(', ')
  const missed = results.filter((item) => item.result !== 'dobrze')
  const first = missed[0]?.topic
  return {
    good: names('dobrze'),
    wrong: names('zle'),
    unknown: names('nie-wiem'),
    points: Math.round(missed.reduce((sum, item) => sum + item.exam_points, 0)),
    start: first ? { id: first, name: nameOf(first) } : null,
  }
}
