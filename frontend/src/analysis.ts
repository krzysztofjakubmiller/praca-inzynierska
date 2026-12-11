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
}

export interface Analysis {
  topics: { id: number; code: string; name: string }[]
  kinds: { code: string; name: string }[]
  tasks: AnalysisTask[]
  params: {
    full_weight_from: number
    older_weight: number
    softening: number
    hours: Record<string, number>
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

// Wzór z arkusza „Matura Tier Lista”: punkty z arkuszy razy waga roku, dzielone przez czas
// nauki tematu. Czas jest łagodzony w stronę średniej, żeby trudny temat nie spadał na dół
// tylko przez to, że długo się go uczy. Najlepszy temat dostaje 10.
export function rankTopics(
  analysis: Analysis,
  tasks: AnalysisTask[],
  olderWeight: number,
): RankedTopic[] {
  const { full_weight_from, softening, hours } = analysis.params
  const weight = (year: number) => (year >= full_weight_from ? 1 : olderWeight)
  const given = Object.values(hours)
  const mean = given.length ? given.reduce((sum, value) => sum + value, 0) / given.length : 1

  const ranked = analysis.topics.map((topic) => {
    const own = tasks.filter((task) => task.topic_id === topic.id)
    const weighted = own.reduce((sum, task) => sum + task.points * weight(task.year), 0)
    const time = hours[topic.code] ?? mean
    const softened = time - (time - mean) * (1 - softening)
    return {
      id: topic.id,
      name: topic.name,
      tasks: own.length,
      points: own.reduce((sum, task) => sum + task.points, 0),
      tier: weighted / softened,
    }
  })
  const best = Math.max(...ranked.map((topic) => topic.tier))
  for (const topic of ranked) topic.tier = best > 0 ? (topic.tier / best) * 10 : 0
  return ranked.sort((a, b) => b.tier - a.tier)
}
