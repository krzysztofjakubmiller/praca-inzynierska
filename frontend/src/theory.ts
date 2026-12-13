import type { Figure } from '@/figures'
import { failure, sendTo, type ResultKind } from '@/practice'

export interface NoteSummary {
  slug: string
  title: string
  exercises: number
  done: number
}

/** Szkic paraboli y = ax² + bx + c do nierówności; labels to podpisy miejsc zerowych od lewej. */
export interface Sketch {
  a: number
  b: number
  c: number
  sign: '>' | '>=' | '<' | '<='
  labels?: string[]
}

export type NoteBlock =
  | { type: 'tekst'; text: string }
  | { type: 'kroki'; steps: string[] }
  | { type: 'lista'; items: string[] }
  | { type: 'tabela'; head: string[]; rows: string[][] }
  | {
      type: 'przyklad'
      task: string
      steps: string[]
      answer: string
      figure?: Figure | null
      sketch?: Sketch
    }
  | { type: 'rysunek'; figure: Figure; caption?: string }
  | ({ type: 'szkic' } & Sketch)

export interface NoteSection {
  title: string
  short: string
  warning: boolean
  blocks: NoteBlock[]
}

export interface Exercise {
  key: string
  content: string
  kind: ResultKind
  steps: string[]
  trap: boolean
  figure: Figure | null
  /** Wynik przychodzi dopiero po dobrym sprawdzeniu. */
  answer: string | null
}

export interface Note {
  title: string
  lead: string
  /** Która to notatka tematu i ile ich jest. */
  position: number
  count: number
  next: { slug: string; title: string } | null
  sections: NoteSection[]
  exercises: Exercise[]
}

async function request<T>(url: string, body?: object): Promise<T> {
  const response = await sendTo(`/api/theory${url}`, body)
  if (!response.ok) throw await failure(response)
  return (await response.json()) as T
}

export function notesInTopic(exam: string, topic: string): Promise<NoteSummary[]> {
  return request(`/${exam}/${topic}`)
}

export function loadNote(exam: string, topic: string, slug: string): Promise<Note> {
  return request(`/${exam}/${topic}/${slug}`)
}

/** Zadanie przykładowe można sprawdzać wiele razy; wynik przychodzi przy dobrej odpowiedzi. */
export function checkExercise(
  key: string,
  answer: string,
): Promise<{ correct: boolean; answer: string | null }> {
  return request(`/exercises/${key}/check`, { answer })
}
