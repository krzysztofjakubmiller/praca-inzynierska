import { API_URL } from '@/access'

export interface TutorStudent {
  id: number
  email: string
  nickname: string | null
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
  const response = await fetch(`${API_URL}/api/tutor${path}`, init)
  if (response.status === 204) return undefined as T
  const body = await response.json().catch(() => null)
  if (response.ok) return body
  throw new Error(Array.isArray(body?.detail) ? body.detail.join(' ') : 'Serwer nie odpowiada.')
}

export const tutorApi = {
  myTutor: () => call<{ tutor: string | null }>('/link'),
  link: (code: string) => call<{ tutor: string }>('/link', 'POST', { code }),
  unlink: () => call<void>('/link', 'DELETE'),
  newCode: () => call<TutorCode>('/code', 'POST'),
  students: () => call<TutorStudent[]>('/students'),
  rename: (id: number, nickname: string) =>
    call<void>(`/students/${id}/nickname`, 'PUT', { nickname }),
  remove: (id: number) => call<void>(`/students/${id}`, 'DELETE'),
}
