import { API_URL } from '@/access'
import type { Exam } from '@/config/exams'

export interface AnalysisCell {
  topic_id: number
  kind: string
  year: number
  month: number
  tasks: number
  points: number
}

export interface Analysis {
  topics: { id: number; code: string; name: string }[]
  kinds: { code: string; name: string }[]
  cells: AnalysisCell[]
  params: {
    recent_years: number
    recent_weight: number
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

export const sheetKey = (cell: { kind: string; year: number; month: number }) =>
  `${cell.kind}-${cell.year}-${cell.month}`

export function sheetsOf(cells: AnalysisCell[]): Sheet[] {
  const sheets = new Map<string, Sheet>()
  for (const { kind, year, month } of cells) {
    sheets.set(sheetKey({ kind, year, month }), { key: sheetKey({ kind, year, month }), kind, year, month })
  }
  return [...sheets.values()].sort((a, b) => a.year - b.year || a.month - b.month)
}

// Wzór z arkusza „Matura Tier Lista”: punkty z arkuszy, najnowsze lata liczone mocniej,
// dzielone przez czas nauki tematu. Czas jest łagodzony w stronę średniej, żeby trudny temat
// nie spadał na dół tylko przez to, że długo się go uczy. Najlepszy temat dostaje 10.
// Najnowsze lata bierzemy ze wszystkich arkuszy egzaminu, nie tylko z filtrowanych, żeby
// odznaczenie rodzaju arkusza nie przesuwało wag.
export function rankTopics(analysis: Analysis, cells: AnalysisCell[]): RankedTopic[] {
  const { recent_years, recent_weight, softening, hours } = analysis.params
  const years = [...new Set(analysis.cells.map((cell) => cell.year))].sort((a, b) => b - a)
  const recent = new Set(years.slice(0, recent_years))
  const given = Object.values(hours)
  const mean = given.length ? given.reduce((sum, value) => sum + value, 0) / given.length : 1

  const ranked = analysis.topics.map((topic) => {
    const own = cells.filter((cell) => cell.topic_id === topic.id)
    const weighted = own.reduce(
      (sum, cell) => sum + cell.points * (recent.has(cell.year) ? recent_weight : 1),
      0,
    )
    const time = hours[topic.code] ?? mean
    const softened = time - (time - mean) * (1 - softening)
    return {
      id: topic.id,
      name: topic.name,
      tasks: own.reduce((sum, cell) => sum + cell.tasks, 0),
      points: own.reduce((sum, cell) => sum + cell.points, 0),
      tier: weighted / softened,
    }
  })
  const best = Math.max(...ranked.map((topic) => topic.tier))
  for (const topic of ranked) topic.tier = best > 0 ? (topic.tier / best) * 10 : 0
  return ranked.sort((a, b) => b.tier - a.tier)
}
