import { API_URL } from '@/access'
import type { Exam } from '@/config/exams'

export interface AnalysisTask {
  id: number
  topic_id: number
  kind: string
  year: number
  month: number
  number: number
  subnumber: number | null
  points: number
  closed: boolean
  checked: boolean
}

export interface Analysis {
  topics: { id: number; code: string; name: string }[]
  kinds: { code: string; name: string }[]
  tasks: AnalysisTask[]
  params: {
    full_points: number
    full_weight_from: number
    older_weight: number
  }
}

// Starsze arkusze mają w bazie mniej punktów, bo nie ma w nich zadań spoza obecnej podstawy.
// Zwykła średnia pokazywałaby przez to wzrost prawie każdego tematu, dlatego liczy się udział
// tematu w punktach, przeliczony na cały arkusz.
export function pointsPerSheet(tasks: AnalysisTask[], topicId: number, fullPoints: number) {
  const sum = (list: AnalysisTask[]) => list.reduce((total, task) => total + task.points, 0)
  return tasks.length
    ? (sum(tasks.filter((task) => task.topic_id === topicId)) / sum(tasks)) * fullPoints
    : 0
}

// Dziesięć zadań oddających zwykły rozkład punktów w temacie: z listy ułożonej od najdroższych
// bierze się dziesięć miejsc w równych odstępach.
export function tenTasks(tasks: AnalysisTask[]) {
  const points = tasks.map((task) => task.points).sort((a, b) => b - a)
  return Array.from(
    { length: 10 },
    (_, index) => points[Math.floor(((index + 0.5) * points.length) / 10)]!,
  )
}

// Im więcej punktów, tym mocniejszy kolor egzaminu. Środek skali jest pominięty, bo ani ciemny,
// ani biały tekst nie byłby na nim czytelny.
export function taskColor(points: number, highest: number) {
  const share = highest > 1 ? (points - 1) / (highest - 1) : 0
  return share > 0.5
    ? {
        background: `color-mix(in srgb, color-mix(in srgb, var(--accent) 75%, black) ${Math.round(64 + share * 36)}%, var(--surface))`,
        color: 'white',
      }
    : {
        background: `color-mix(in srgb, var(--accent) ${Math.round(14 + share * 48)}%, var(--surface))`,
        color: 'var(--ink)',
      }
}

export interface Sheet {
  key: string
  kind: string
  year: number
  month: number
}

export interface RankedTopic {
  id: number
  code: string
  name: string
  tasks: number
  points: number
  tier: number
}

export async function loadAnalysis(exam: Exam['id']): Promise<Analysis> {
  const response = await fetch(`${API_URL}/api/analiza/${exam}`)
  if (!response.ok) throw new Error(`backend odpowiedział kodem ${response.status}`)
  return response.json()
}

export const sheetKey = (task: { kind: string; year: number; month: number }) =>
  `${task.kind}-${task.year}-${task.month}`

export function sheetsOf(tasks: AnalysisTask[]): Sheet[] {
  const sheets = new Map<string, Sheet>()
  for (const { kind, year, month } of tasks) {
    const key = sheetKey({ kind, year, month })
    sheets.set(key, { key, kind, year, month })
  }
  return [...sheets.values()].sort((a, b) => a.year - b.year || a.month - b.month)
}

// Punkty tematu ze wszystkich arkuszy, starsze lata z mniejszą wagą. Najlepszy temat dostaje 10.
export function rankTopics(
  analysis: Analysis,
  tasks: AnalysisTask[],
  olderWeight: number,
): RankedTopic[] {
  const weight = (year: number) => (year >= analysis.params.full_weight_from ? 1 : olderWeight)
  const ranked = analysis.topics.map((topic) => {
    const own = tasks.filter((task) => task.topic_id === topic.id)
    return {
      id: topic.id,
      code: topic.code,
      name: topic.name,
      tasks: own.length,
      points: own.reduce((sum, task) => sum + task.points, 0),
      tier: own.reduce((sum, task) => sum + task.points * weight(task.year), 0),
    }
  })
  const best = Math.max(...ranked.map((topic) => topic.tier))
  for (const topic of ranked) topic.tier = best > 0 ? (topic.tier / best) * 10 : 0
  return ranked.sort((a, b) => b.tier - a.tier)
}

// Najnowszy arkusz danego rodzaju na tle wszystkich wcześniejszych tego rodzaju.
export function compareLatest({ topics, tasks, params }: Analysis, kind: string) {
  const ofKind = tasks.filter((task) => task.kind === kind)
  const sheets = sheetsOf(ofKind)
  const latest = sheets[sheets.length - 1]!
  const latestTasks = ofKind.filter((task) => sheetKey(task) === latest.key)
  const pastTasks = ofKind.filter((task) => sheetKey(task) !== latest.key)
  const rows = topics.map((topic) => ({
    id: topic.id,
    name: topic.name,
    now: pointsPerSheet(latestTasks, topic.id, params.full_points),
    before: pointsPerSheet(pastTasks, topic.id, params.full_points),
  }))
  const pastOrder = [...rows].sort((a, b) => b.before - a.before).map((row) => row.id)
  return {
    latest,
    past: sheets.slice(0, -1),
    // W jednym arkuszu wiele tematów ma tyle samo punktów. O kolejności decyduje wtedy to, ile
    // dawały wcześniej, żeby strzałki nie pokazywały przypadkowych przeskoków.
    topics: rows
      .filter((row) => row.now > 0)
      .sort((a, b) => b.now - a.now || b.before - a.before)
      .map((row, index) => ({
        ...row,
        place: index + 1,
        moved: pastOrder.indexOf(row.id) - index,
      })),
  }
}
