import { computed, ref } from 'vue'
import { API_URL } from '@/access'
import { EXAMS, type Exam } from '@/config/exams'

export type DailyReviews = 'malo' | 'srednio' | 'duzo'
export type LearningDifficulties = 'brak' | 'specyficzne' | 'dyskalkulia'

export interface ProfileSettings {
  /** Egzaminy, na które uczeń ma bilet; puste, dopóki żadnego nie wybrał. */
  exams: Exam['id'][]
  exam_year: number
  target_percent: number | null
  theme: 'light' | 'dark'
  dark_shade: 'grey' | 'black' | 'navy'
  daily_reviews: DailyReviews
  learning_difficulties: LearningDifficulties
  /** „Byle zdać”: mapa matury podstawowej prowadzi najpierw przez najłatwiejsze tematy. */
  just_pass: boolean
}

export interface Profile extends ProfileSettings {
  /** Role dodatkowe, nadawane w panelu. */
  is_admin: boolean
  is_tutor: boolean
  /** Uczeń z podpiętym korepetytorem, czyli ma stronę „Praca domowa”. */
  has_tutor: boolean
  /** Korepetytor zadał coś, czego uczeń jeszcze nie widział na liście. */
  new_homework: boolean
  exam_years: number[]
  exam_dates: Record<Exam['id'], string>
  /** Ile powtórek może przyjść jednego dnia przy wybranym daily_reviews; liczby zna backend. */
  daily_review_limit: number
}

function send(init: RequestInit = {}): Promise<Response> {
  return fetch(`${API_URL}/api/profile`, {
    ...init,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
  })
}

// null oznacza, że nikt nie jest zalogowany.
export async function loadProfile(): Promise<Profile | null> {
  const response = await send()
  if (response.status === 401) return null
  if (!response.ok) throw new Error(`backend odpowiedział kodem ${response.status}`)
  return response.json()
}

// Zwraca zapisany profil albo komunikaty backendu do pokazania przy ustawieniach.
export async function saveProfile(settings: ProfileSettings): Promise<Profile | string[]> {
  const response = await send({ method: 'PUT', body: JSON.stringify(settings) })
  const body = await response.json().catch(() => null)
  if (response.ok) return body
  if (!Array.isArray(body?.detail)) {
    throw new Error(`backend odpowiedział kodem ${response.status}`)
  }
  return body.detail
}

/** Dane do wykresów postępu z backendu; dni i powtórki liczone od dziś w strefie ucznia. */
export interface StatsIn {
  today: string
  days: number[]
  /** null, gdy uczeń nie ma jeszcze rozwiązań z tego egzaminu. */
  recent_score: number | null
  reviews_ahead: number[]
  overdue: number
  /** Fakty do odznak, których nie widać w postępie na mapie. */
  badges: { solved: boolean; recovered: boolean; sheet: boolean; reviews: boolean }
}

export async function loadStats(exam: string): Promise<StatsIn> {
  const response = await fetch(`${API_URL}/api/profile/stats/${exam}`, {
    credentials: 'include',
  })
  if (!response.ok) throw new Error(`backend odpowiedział kodem ${response.status}`)
  return response.json()
}

// Profil zalogowanego ucznia, wspólny dla całej aplikacji: motyw, ustawienia i strony konta
// czytają i zmieniają ten sam obiekt. null, gdy nikt nie jest zalogowany.
export const profile = ref<Profile | null>(null)

/** Egzaminy z konta, w stałej kolejności. Tylko między nimi przełącza menu. */
export const myExams = computed(() =>
  EXAMS.filter((exam) => profile.value?.exams.includes(exam.id)),
)

// Egzamin, który konto pokazuje na początku. Przy obu maturach jest nim rozszerzenie.
export const profileExamId = computed<Exam['id']>(() => {
  const exams = profile.value?.exams ?? []
  if (exams.includes('matura-rozszerzona')) return 'matura-rozszerzona'
  return exams[0] ?? 'matura-podstawowa'
})

let loading: Promise<void> | null = null

// Kilka stron może poprosić o profil naraz (aplikacja przy starcie i konto), a zapytanie idzie jedno.
export function refreshProfile(): Promise<void> {
  loading ??= loadProfile()
    .then((loaded) => {
      profile.value = loaded
    })
    .finally(() => {
      loading = null
    })
  return loading
}

function settingsOf(current: Profile): ProfileSettings {
  return {
    exams: current.exams,
    exam_year: current.exam_year,
    target_percent: current.target_percent,
    theme: current.theme,
    dark_shade: current.dark_shade,
    daily_reviews: current.daily_reviews,
    learning_difficulties: current.learning_difficulties,
    just_pass: current.just_pass,
  }
}

// Zmianę widać od razu, a gdy serwer jej nie przyjmie, profil wraca do poprzedniego stanu.
// Zwraca komunikaty backendu; pusta lista oznacza zapis. Bez zalogowania nie robi nic.
export async function updateProfile(changes: Partial<ProfileSettings>): Promise<string[]> {
  const before = profile.value
  if (!before) return []
  profile.value = { ...before, ...changes }
  try {
    const result = await saveProfile({ ...settingsOf(before), ...changes })
    if (Array.isArray(result)) {
      profile.value = before
      return result
    }
    profile.value = result
    return []
  } catch (error) {
    profile.value = before
    throw error
  }
}
