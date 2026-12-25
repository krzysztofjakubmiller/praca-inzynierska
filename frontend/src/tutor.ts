import { API_URL } from '@/access'
import type { AccountActivity } from '@/activity'
import type { Homework, NewHomework } from '@/homework'
import type { AccountDetails, StudentBriefs } from '@/panel/api'
import type { StatsIn } from '@/profile'
import type { SolvedSheet } from '@/sheets'

export interface TutorStudent {
  id: number
  label: string
  nickname: string | null
}

export interface TutorStudentDetails extends TutorStudent {
  exams: string[]
  /** Stały dzień zajęć, 0 to poniedziałek; null, dopóki korepetytor go nie wpisze. */
  lesson_weekday: number | null
  studied_topics: Record<string, string[]>
  // Tematy do zaznaczenia według egzaminu, tylko matury ucznia. Na E8 są tematy z książki.
  topics: Record<string, { code: string; name: string }[]>
}

/** Arkusz ułożony przez korepetytora dla jego uczniów. */
export interface TutorSheet {
  id: number
  key: string
  exam: string
  title: string
  tasks: number
  points: number
  minutes: number
}

export interface TutorCode {
  code: string
  expires_at: string
}

// Odpowiedź z listą komunikatów to odmowa do pokazania przy polu; inna to awaria serwera.
async function call<T>(path: string, method = 'GET', data?: object): Promise<T> {
  const init: RequestInit = {
    method,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
  }
  if (data) init.body = JSON.stringify(data)
  const response = await fetch(`${API_URL}/api/tutor${path}`, init).catch(() => null)
  if (response?.status === 204) return undefined as T
  const body = await response?.json().catch(() => null)
  if (response?.ok) return body
  // Przy złym formacie danych, np. dacie z rokiem 20277, detail to obiekty, a nie komunikaty.
  if (typeof body?.detail?.[0] === 'object') throw new Error('Sprawdź wpisane dane.')
  throw new Error(Array.isArray(body?.detail) ? body.detail.join(' ') : 'Serwer nie odpowiada.')
}

export const tutorApi = {
  myTutor: () => call<{ tutor: string | null }>('/link'),
  link: (code: string) => call<{ tutor: string }>('/link', 'POST', { code }),
  unlink: () => call<void>('/link', 'DELETE'),
  newCode: () => call<TutorCode>('/code', 'POST'),
  students: () => call<TutorStudent[]>('/students'),
  activity: (first: string, last: string) =>
    call<AccountActivity[]>(`/activity?first=${first}&last=${last}`),
  rename: (id: number, nickname: string) =>
    call<void>(`/students/${id}/nickname`, 'PUT', { nickname }),
  remove: (id: number) => call<void>(`/students/${id}`, 'DELETE'),
  student: (id: number) => call<TutorStudentDetails>(`/students/${id}`),
  stats: (id: number, exam: string) => call<StatsIn>(`/students/${id}/stats/${exam}`),
  sheets: (id: number, exam: string) => call<SolvedSheet[]>(`/students/${id}/sheets/${exam}`),
  saveTopics: (id: number, topics: Record<string, string[]>) =>
    call<Pick<TutorStudentDetails, 'studied_topics'>>(`/students/${id}/topics`, 'PUT', { topics }),
  saveLesson: (id: number, weekday: number) =>
    call<void>(`/students/${id}/lesson`, 'PUT', { weekday }),
  homework: (id: number) => call<Homework[]>(`/students/${id}/homework`),
  assign: (id: number, work: NewHomework) =>
    call<Homework[]>(`/students/${id}/homework`, 'POST', work),
  changeHomework: (id: number, workId: number, work: NewHomework) =>
    call<Homework[]>(`/students/${id}/homework/${workId}`, 'PUT', work),
  removeHomework: (id: number, workId: number) =>
    call<Homework[]>(`/students/${id}/homework/${workId}`, 'DELETE'),
  ownSheets: () => call<TutorSheet[]>('/sheets'),
  sheetAnswers: (exam: string, key: string) =>
    call<{ task_id: number; key: string }[]>(`/sheets/${exam}/${key}/answers`),
  addSheet: (sheet: { exam: string; title: string; task_ids: number[] }) =>
    call<TutorSheet[]>('/sheets', 'POST', sheet),
  removeSheet: (id: number) => call<TutorSheet[]>(`/sheets/${id}`, 'DELETE'),
  /** Koszt AI i wszystkie zapisane dane ucznia; tylko dla korepetytora z rolą administratora. */
  data: (id: number) => call<AccountDetails>(`/students/${id}/data`),
  briefs: (id: number) => call<StudentBriefs>(`/students/${id}/briefs`),
  writeBrief: (id: number) => call<StudentBriefs>(`/students/${id}/briefs`, 'POST'),
  removeBrief: (id: number, briefId: number) =>
    call<StudentBriefs>(`/students/${id}/briefs/${briefId}`, 'DELETE'),
}
