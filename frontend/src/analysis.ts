import { API_URL } from '@/access'
import type { Exam } from '@/config/exams'

export interface AnalysisTask {
  topic_id: number
  kind: string
  year: number
  month: number
  points: number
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
  /** Punkty z tematu w typowym arkuszu, np. 4,5 z 50. */
  points: number
  /** W ilu arkuszach temat się pojawił. */
  sheets: number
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

// Starsze arkusze mają w bazie mniej punktów, bo nie ma w nich zadań spoza obecnej podstawy.
// Dlatego temat dostaje swój udział w punktach przeliczony na cały arkusz, a nie zwykłą średnią.
export function rankTopics({ topics, params }: Analysis, tasks: AnalysisTask[]): RankedTopic[] {
  const weighted = (task: AnalysisTask) =>
    task.points * (task.year >= params.full_weight_from ? 1 : params.older_weight)
  const sum = (list: AnalysisTask[]) => list.reduce((total, task) => total + weighted(task), 0)
  const all = sum(tasks)
  return topics
    .map((topic) => {
      const own = tasks.filter((task) => task.topic_id === topic.id)
      return {
        ...topic,
        points: all ? (sum(own) / all) * params.full_points : 0,
        sheets: sheetsOf(own).length,
      }
    })
    .filter((topic) => topic.points > 0)
    .sort((a, b) => b.points - a.points)
}
