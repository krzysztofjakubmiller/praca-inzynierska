import { progressShare } from './progress'
import type { MapProgress, TopicMap } from './types'

export type NextStep =
  | { kind: 'diagnostic' }
  | { kind: 'reviews'; count: number }
  | { kind: 'continue'; stationId: string }

/** Wszystkie zadania, które czekają na powtórkę, ze wszystkich tematów. */
export function dueTotal(progress: MapProgress<string> | undefined): number {
  return Object.values(progress?.topics ?? {}).reduce((sum, topic) => sum + (topic?.due ?? 0), 0)
}

/**
 * Co uczeń powinien zrobić teraz. Kto nie zrobił jeszcze żadnego zadania, zaczyna od arkusza
 * diagnostycznego, o ile ten na niego czeka. Potem powtórki, a gdy ich nie ma, dalej ostatnio
 * robiony temat, a gdy jest skończony albo go nie ma, pierwszy z planu nauki. Bez planu
 * zostaje temat startowy mapy. Przy „Byle zdać” zaczęty temat spoza listy only nie zatrzymuje.
 */
export function nextStep(
  map: TopicMap,
  progress: MapProgress<string> | undefined,
  diagnosticWaits: boolean,
  planned?: string,
  only?: readonly string[],
): NextStep {
  const started = Object.values(progress?.topics ?? {}).some((topic) => topic?.done)
  if (diagnosticWaits && !started) return { kind: 'diagnostic' }
  const count = dueTotal(progress)
  if (count > 0) return { kind: 'reviews', count }
  const last = progress?.lastStation
  const finished = last && progressShare(progress.topics[last]) === 1
  const outside = last && only && !only.includes(last)
  if (planned && (!last || finished || outside)) return { kind: 'continue', stationId: planned }
  return { kind: 'continue', stationId: last ?? map.graph.start }
}
