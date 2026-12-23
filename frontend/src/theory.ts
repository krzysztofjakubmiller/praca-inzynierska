import type { Figure } from '@/figures'
import { TOPIC_MAPS } from '@/maps'
import { failure, sendTo, type ResultKind } from '@/practice'

export interface NoteSummary {
  slug: string
  title: string
  /** Przykładowa notatka, którą można przeczytać bez konta. */
  open: boolean
  exercises: number
  done: number
}

export interface TopicNotes {
  topic: string
  notes: NoteSummary[]
}

/** Nazwa tematu z mapy egzaminu, a gdy go tam nie ma, z mapy innego egzaminu. */
export function topicName(exam: string, topic: string): string {
  if (topic === 'fundamenty') return 'Fundamenty'
  const own = TOPIC_MAPS.find((map) => map.examId === exam)
  const map = own?.graph.stations[topic] ? own : TOPIC_MAPS.find((item) => item.graph.stations[topic])
  return map?.graph.stations[topic]?.name ?? topic
}

/** Szkic paraboli y = ax² + bx + c do nierówności; labels to podpisy miejsc zerowych od lewej. */
export interface Sketch {
  a: number
  b: number
  c: number
  sign: '>' | '>=' | '<' | '<='
  labels?: string[]
}

export interface Example {
  task: string
  steps: string[]
  answer: string
  figure?: Figure | null
  sketch?: Sketch
}

export type NoteBlock =
  | { type: 'tekst'; text: string }
  | { type: 'kroki'; steps: string[] }
  | { type: 'lista'; items: string[] }
  | { type: 'tabela'; head: string[]; rows: string[][] }
  | ({ type: 'przyklad' } & Example)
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
  /** Nad ćwiczeniem stoi ten sam rodzaj zadania z innymi liczbami, rozwiązany. */
  title?: string | null
  example?: Example | null
  /** Wynik przychodzi dopiero po dobrym sprawdzeniu. */
  answer: string | null
}

/** Przykład rozwiązany krok po kroku i ćwiczenie tego samego rodzaju z podpunktami. */
export interface Practice {
  title: string
  example: Example
  task: string
  items: { content: string; solution: string }[]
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
  practice: Practice[]
}

async function request<T>(url: string, body?: object): Promise<T> {
  const response = await sendTo(`/api/theory${url}`, body)
  if (!response.ok) throw await failure(response)
  return (await response.json()) as T
}

export function notesInExam(exam: string): Promise<TopicNotes[]> {
  return request(`/${exam}`)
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
