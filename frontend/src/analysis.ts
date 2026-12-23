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

// Od ilu punktów zadanie jest średnie, a od ilu duże. Na rozszerzeniu zadania są droższe.
export const TASK_SIZES: Record<Exam['id'], { medium: number; large: number }> = {
  e8: { medium: 2, large: 3 },
  'matura-podstawowa': { medium: 2, large: 3 },
  'matura-rozszerzona': { medium: 3, large: 5 },
}

// Na początku tematy, w których duże zadania trafiają się najczęściej.
export function sizesByTopic({ topics }: Analysis, tasks: AnalysisTask[], exam: Exam['id']) {
  const { medium, large } = TASK_SIZES[exam]
  return topics
    .map((topic) => {
      const own = tasks.filter((task) => task.topic_id === topic.id)
      return {
        name: topic.name,
        tasks: own.length,
        small: own.filter((task) => task.points < medium).length,
        medium: own.filter((task) => task.points >= medium && task.points < large).length,
        large: own.filter((task) => task.points >= large).length,
      }
    })
    .filter((row) => row.tasks > 0)
    .sort((a, b) => b.large / b.tasks - a.large / a.tasks || b.medium / b.tasks - a.medium / a.tasks)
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
  share: number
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

// Udział tematu w punktach z podanych zadań, starsze lata z mniejszą wagą.
export function rankTopics(
  analysis: Analysis,
  tasks: AnalysisTask[],
  olderWeight: number,
): RankedTopic[] {
  const weight = (year: number) => (year >= analysis.params.full_weight_from ? 1 : olderWeight)
  const weighted = (list: AnalysisTask[]) =>
    list.reduce((sum, task) => sum + task.points * weight(task.year), 0)
  const total = weighted(tasks)
  const ranked = analysis.topics.map((topic) => {
    const own = tasks.filter((task) => task.topic_id === topic.id)
    return {
      id: topic.id,
      code: topic.code,
      name: topic.name,
      tasks: own.length,
      points: own.reduce((sum, task) => sum + task.points, 0),
      share: total > 0 ? weighted(own) / total : 0,
    }
  })
  return ranked.sort((a, b) => b.share - a.share)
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
