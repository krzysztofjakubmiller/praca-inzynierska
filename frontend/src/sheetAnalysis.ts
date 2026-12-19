import { finalPoints, type SheetResultTask } from '@/sheets'

export type Outcome = 'full' | 'partial' | 'none'

export function outcome(task: SheetResultTask): Outcome {
  const points = finalPoints(task)
  if (points === task.max_points) return 'full'
  return points > 0 ? 'partial' : 'none'
}

/**
 * Zadania w kolejności rozwiązywania. W arkuszu oddanym w całości wszystkie mają ten sam czas
 * zapisu, więc zostaje kolejność z arkusza. Zadania bez odpowiedzi idą na koniec.
 */
export function inSolvingOrder(tasks: SheetResultTask[]): SheetResultTask[] {
  const time = (task: SheetResultTask) =>
    task.solved_at ? Date.parse(task.solved_at) : Number.MAX_SAFE_INTEGER
  return [...tasks].sort((a, b) => time(a) - time(b))
}

export interface PaceStop {
  task: SheetResultTask
  /** Sekundy przy zadaniach i punkty razem z tym zadaniem. */
  seconds: number
  points: number
}

export function paceStops(tasks: SheetResultTask[]): PaceStop[] {
  let seconds = 0
  let points = 0
  return inSolvingOrder(tasks).map((task) => {
    seconds += task.seconds
    points += finalPoints(task)
    return { task, seconds, points }
  })
}

/** Najdłuższa seria zadań z kompletem punktów. */
export function longestStreak(tasks: SheetResultTask[]): number {
  let longest = 0
  let current = 0
  for (const task of inSolvingOrder(tasks)) {
    current = outcome(task) === 'full' ? current + 1 : 0
    longest = Math.max(longest, current)
  }
  return longest
}

function highest(
  tasks: SheetResultTask[],
  value: (task: SheetResultTask) => number,
): SheetResultTask | null {
  return tasks.reduce<SheetResultTask | null>(
    (best, task) => (best && value(best) >= value(task) ? best : task),
    null,
  )
}

/** Zadanie na komplet punktów, które zajęło najmniejszą część planowanego czasu. */
export function fastestTask(tasks: SheetResultTask[]): SheetResultTask | null {
  const quick = tasks.filter(
    (task) => outcome(task) === 'full' && task.seconds > 0 && task.seconds < task.plan_seconds,
  )
  return highest(quick, (task) => -task.seconds / task.plan_seconds)
}

/** Zadanie na komplet punktów, które zajęło najwięcej czasu ponad plan. */
export function hardestWin(tasks: SheetResultTask[]): SheetResultTask | null {
  const slow = tasks.filter((task) => outcome(task) === 'full' && task.seconds > task.plan_seconds)
  return highest(slow, (task) => task.seconds - task.plan_seconds)
}
