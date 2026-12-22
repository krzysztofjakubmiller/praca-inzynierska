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
 * robiony temat, a bez niego temat startowy mapy.
 */
export function nextStep(
  map: TopicMap,
  progress: MapProgress<string> | undefined,
  diagnosticWaits: boolean,
): NextStep {
  const started = Object.values(progress?.topics ?? {}).some((topic) => topic?.done)
  if (diagnosticWaits && !started) return { kind: 'diagnostic' }
  const count = dueTotal(progress)
  if (count > 0) return { kind: 'reviews', count }
  return { kind: 'continue', stationId: progress?.lastStation ?? map.graph.start }
}
