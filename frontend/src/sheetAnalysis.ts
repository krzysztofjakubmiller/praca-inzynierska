import { finalPoints, topicScores, type SheetResultTask } from '@/sheets'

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

export interface ClockArc {
  task: SheetResultTask
  /** Początek i koniec zadania jako część tarczy, od 0 do 1. */
  from: number
  to: number
}

/** Tarcza to czas egzaminu, a gdy zadania zajęły więcej, to cały czas przy zadaniach. */
export function clockArcs(tasks: SheetResultTask[], examSeconds: number): ClockArc[] {
  const whole = Math.max(
    examSeconds,
    tasks.reduce((sum, task) => sum + task.seconds, 0),
  )
  let seconds = 0
  return inSolvingOrder(tasks).map((task) => {
    const from = seconds / whole
    seconds += task.seconds
    return { task, from, to: seconds / whole }
  })
}

/** Tematy ze straconymi punktami, od największej straty. */
export function lostPoints(tasks: SheetResultTask[]): { name: string; lost: number }[] {
  return topicScores(tasks)
    .map((topic) => ({ name: topic.name, lost: topic.max_points - topic.points }))
    .filter((topic) => topic.lost > 0)
    .sort((a, b) => b.lost - a.lost)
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

/** Zadania na komplet punktów zrobione szybciej niż plan, od najmniejszej części planu. */
export function quickTasks(tasks: SheetResultTask[]): SheetResultTask[] {
  return tasks
    .filter(
      (task) => outcome(task) === 'full' && task.seconds > 0 && task.seconds < task.plan_seconds,
    )
    .sort((a, b) => a.seconds / a.plan_seconds - b.seconds / b.plan_seconds)
    .slice(0, 3)
}

/** Zadania, które zajęły najwięcej czasu, bez względu na punkty. */
export function longestTasks(tasks: SheetResultTask[]): SheetResultTask[] {
  return tasks
    .filter((task) => task.seconds > 0)
    .sort((a, b) => b.seconds - a.seconds)
    .slice(0, 3)
}

/** Zadanie na komplet punktów, które zajęło najwięcej czasu ponad plan. */
export function hardestWin(tasks: SheetResultTask[]): SheetResultTask | null {
  const slow = tasks.filter((task) => outcome(task) === 'full' && task.seconds > task.plan_seconds)
  return highest(slow, (task) => task.seconds - task.plan_seconds)
}
