import { API_URL, authorization, forgetPassword } from '@/access'
import type { AccountActivity } from '@/activity'
import type { Figures } from '@/figures'
import type { Feedback, Rating, ResultKind } from '@/practice'
import type { Sheet, SheetResult } from '@/sheets'
import type { WeekReport } from '@/weekly'
import router from '@/router'

export type ReviewStatus = 'do-sprawdzenia' | 'sprawdzone'
/** „bez-wariantu”: zadanie zostaje w oryginale, np. dowód, w którym każdy wariant to to samo. */
export type TemplateStatus = ReviewStatus | 'bez-wariantu'
export type AnswerFormat =
  'wielokrotny-wybor' | 'prawda-falsz' | 'dobieranie' | 'dwa-wybory' | 'otwarte'

export interface SheetSourceTask {
  id: number
  number: number
  subnumber: number | null
  topic: string
  points: number
  problems: string[]
  without_variant: boolean
}

export interface SheetSource {
  key: string
  problems: string[]
  tasks: SheetSourceTask[]
}

export interface CompositionSelection {
  exam: string
  title: string
  sources: string[]
  task_ids: number[]
  whole: boolean
  shuffle: boolean
  /** Wersja na lekcję ma inne liczby, więc każde zadanie musi mieć sprawdzony szablon. */
  lesson: boolean
  seed: number
}

export interface CompositionSummary {
  id: number
  exam: string
  title: string
  frozen: boolean
  editions: string[]
  approved: boolean
}

export interface Option {
  code: string
  name: string
}

export interface ExamOptions extends Option {
  /** tasks to liczba zadań tematu w bazie, niezależnie od statusu. */
  topics: (Option & { tasks: number })[]
  sources: Option[]
  /** code to klucz arkusza, np. 'maj-2026-5-2023'. */
  sheets: (Option & { tasks: number })[]
}

export interface TaskSummary {
  id: number
  exam: string
  topic: string
  source: string
  year: number
  formula: number
  number: number
  subnumber: number | null
  content: string
  review_status: ReviewStatus
  /** null, gdy zadanie nie ma szablonu wariantów. */
  template_status: TemplateStatus | null
  /** Komentarze do szablonu, których nikt jeszcze nie odhaczył jako poprawione. */
  open_comments: number
}

/** Zasady oceniania zadania otwartego: wyniki dla programu, zasady i uwagi CKE dla AI. */
export interface Scoring {
  results: { part?: string; label?: string; expected: string; kind: ResultKind; points?: number }[]
  rules: string
  notes?: string | null
}

/** Sekcje z dokumentu CKE przy zadaniu otwartym; czyta je model, nie uczeń. */
export interface CkeSections {
  scoring: Scoring | null
  solutions: { name: string; content: string }[] | null
  specific_difficulties: string | null
  dyscalculia: { rules?: string; notes?: string } | null
}

export interface TaskUpdate extends CkeSections {
  topic: string
  source: string
  year: number
  month: number
  number: number
  subnumber: number | null
  max_points: number
  content: string
  has_figure: boolean
  answer_format: AnswerFormat
  choices: Record<string, string> | null
  /** Tekst w środku tabeli przy dobieraniu; przy innych formatach null. */
  connector: string | null
  figures: Figures | null
  answer: string | null
  review_status: ReviewStatus
}

export interface TaskDetails extends TaskUpdate {
  id: number
  exam: string
  formula: number
  read_method: string
  read_model: string | null
  ai_content: string | null
}

export interface TemplateCheck {
  passed: boolean
  problems: string[]
  /** Brak przy szablonie, który odpadł już na formacie. */
  successful?: number
  draws?: number
  distinct?: number
}

/** Oryginał (variant null) albo wariant tak, jak zobaczy go uczeń. */
export interface TemplatePreview {
  variant: Record<string, number | string> | null
  content: string
  choices: Record<string, string> | null
  figures: Figures | null
  answer: string
  /** Zasady oceniania zadania otwartego z liczbami wariantu; panel ich nie pokazuje. */
  scoring: Record<string, unknown> | null
}

/** Uwaga do szablonu; variant null to oryginał albo szablon w ogóle. */
export interface TemplateComment {
  id: number
  variant: Record<string, number | string> | null
  whole_template: boolean
  text: string
  done: boolean
  created_at: string
}

export interface TemplateDetails {
  body: Record<string, unknown>
  ai_body: Record<string, unknown> | null
  read_method: string
  read_model: string | null
  review_status: TemplateStatus
  check_result: TemplateCheck
  preview: TemplatePreview[]
  comments: TemplateComment[]
}

/** Szablon na stronie całego tematu: źródło zadania, stan i podgląd wariantów. */
export interface TopicTemplate {
  task_id: number
  source: string
  year: number
  formula: number
  number: number
  subnumber: number | null
  review_status: TemplateStatus
  check_result: TemplateCheck
  preview: TemplatePreview[]
  comments: TemplateComment[]
}

export interface TaskFilters {
  exam?: string
  topic?: string
  status?: string
  /** 'true' albo 'false'; pusty tekst to wszystkie zadania. */
  has_figure?: string
  /** 'true': tylko zadania otwarte bez zasad oceniania. */
  without_scoring?: string
  /** Status szablonu wariantów albo 'brak'. */
  template?: string
  sheet?: string
  /** 'true': tylko zadania z nieodhaczonymi komentarzami do szablonu. */
  commented?: string
}

/** Temat albo arkusz, którego szablony panel pokazuje i akceptuje naraz. */
export interface TemplateGroup {
  exam: string
  topic: string
  sheet: string
}

// Backend odrzuca błędne dane kodem 422 z listą problemów po polsku.
export class Rejected extends Error {
  constructor(readonly problems: string[]) {
    super(problems.join('\n'))
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_URL}/api/panel${path}`, {
    ...init,
    credentials: 'include',
    headers: {
      ...authorization(),
      ...(init.body ? { 'Content-Type': 'application/json' } : {}),
    },
  }).catch(() => null)
  if (response?.status === 204) return undefined as T
  if (response?.status === 401) {
    // Hasło panelu zmieniło się na serwerze, więc zapamiętane trzeba wpisać jeszcze raz.
    forgetPassword()
    await router.push({
      name: 'panel-access',
      query: { dalej: router.currentRoute.value.fullPath },
    })
  }

  const body = await response?.json().catch(() => null)
  if (response?.ok) return body as T

  // FastAPI przy złym formacie zapytania wstawia do detail obiekty z polem msg zamiast tekstów.
  if (Array.isArray(body?.detail)) {
    throw new Rejected(
      body.detail.map((item: string | { msg: string }) =>
        typeof item === 'string' ? item : item.msg,
      ),
    )
  }
  throw new Rejected(['serwer nie odpowiada albo zgłosił błąd, czy backend jest uruchomiony?'])
}

function json(method: string, data: unknown): RequestInit {
  return { method, body: JSON.stringify(data) }
}

export const panelApi = {
  options: () => request<ExamOptions[]>('/options'),
  tasks: (filters: TaskFilters) => {
    const params = new URLSearchParams(
      Object.entries(filters).filter((entry): entry is [string, string] => Boolean(entry[1])),
    )
    return request<TaskSummary[]>(`/tasks?${params}`)
  },
  task: (id: number) => request<TaskDetails>(`/tasks/${id}`),
  save: (id: number, task: TaskUpdate) => request<TaskDetails>(`/tasks/${id}`, json('PUT', task)),
  remove: (id: number) => request<void>(`/tasks/${id}`, { method: 'DELETE' }),
  changeTopic: (ids: number[], topic: string) =>
    request<{ changed: number }>('/tasks/topic', json('POST', { ids, topic })),
  reopen: (ids: number[]) => request<{ changed: number }>('/tasks/reopen', json('POST', { ids })),
  next: (after: number) => request<{ id: number | null }>(`/next?after=${after}`),
  // Plik w formacie importu; tu potrzebne są tylko kody do nazwy pliku.
  exportTasks: (ids: number[]) =>
    request<{ exam: string; topic: string }>('/export', json('POST', { ids })),
  previewFigures: (figures: Figures) =>
    request<{ figures: Figures | null; problems: string[] }>('/figures', json('POST', figures)),
  importText: (text: string) => request<{ ids: number[] }>('/import', json('POST', { text })),
  importScoring: (text: string) =>
    request<{ ids: number[]; skipped: string[] }>('/import-scoring', json('POST', { text })),
  // null, gdy zadanie nie ma jeszcze szablonu.
  template: (id: number) => request<TemplateDetails | null>(`/tasks/${id}/template`),
  saveTemplate: (id: number, body: unknown) =>
    request<TemplateDetails>(`/tasks/${id}/template`, json('PUT', { body })),
  acceptTemplate: (id: number) =>
    request<TemplateDetails>(`/tasks/${id}/template/accept`, { method: 'POST' }),
  templateWithoutVariant: (id: number) =>
    request<TemplateDetails>(`/tasks/${id}/template/without-variant`, { method: 'POST' }),
  removeTemplate: (id: number) => request<void>(`/tasks/${id}/template`, { method: 'DELETE' }),
  groupTemplates: (group: TemplateGroup) =>
    request<TopicTemplate[]>(`/templates/preview?${new URLSearchParams({ ...group })}`),
  // Backend sprawdza każdy szablon od nowa i akceptuje tylko te, które przeszły.
  acceptGroupTemplates: (group: TemplateGroup) =>
    request<{ accepted: number[]; failed: number[] }>('/templates/accept', json('POST', group)),
  addTemplateComment: (
    id: number,
    comment: Pick<TemplateComment, 'variant' | 'whole_template' | 'text'>,
  ) => request<TemplateComment[]>(`/tasks/${id}/template/comments`, json('POST', comment)),
  markTemplateComment: (commentId: number, done: boolean) =>
    request<TemplateComment[]>(`/template-comments/${commentId}`, json('PATCH', { done })),
  aiGrades: () => request<AiGrade[]>('/ai/grades'),
  setTutorPoints: (id: number, points: number) =>
    request<void>(`/ai/grades/${id}/tutor-points`, json('PUT', { points })),
  ratings: (changed: boolean) => request<DifficultyRating[]>(`/ai/ratings?changed=${changed}`),
  survey: () => request<SurveyResults>('/survey'),
  sheetAttempts: () => request<SheetAttempt[]>('/sheets'),
  sheetAttempt: (id: number) => request<SheetResult & { student: string }>(`/sheets/${id}`),
  startedSheets: () => request<StartedSheet[]>('/progress/sheets'),
  startedSheet: (id: number) => request<SolvedTask[]>(`/progress/sheets/${id}`),
  studentHistory: (id: number) => request<SolvedTask[]>(`/progress/students/${id}`),
  sheetSources: (exam: string) => request<SheetSource[]>(`/sheet-compositions/sources/${exam}`),
  sheetCompositions: () => request<CompositionSummary[]>('/sheet-compositions'),
  sheetComposition: (id: number) =>
    request<CompositionSummary & { selection: CompositionSelection; problems: string[] }>(
      `/sheet-compositions/${id}`,
    ),
  drawComposition: (data: Pick<CompositionSelection, 'exam' | 'sources' | 'seed'> & { points: number }) =>
    request<{ task_ids: number[] }>('/sheet-compositions/draw', json('POST', data)),
  saveComposition: (data: CompositionSelection) =>
    request<CompositionSummary & { problems: string[] }>('/sheet-compositions', json('POST', data)),
  approveComposition: (id: number) =>
    request<CompositionSummary>(`/sheet-compositions/${id}/approve`, { method: 'POST' }),
  compositionPreview: (id: string, edition: string) =>
    request<{ sheet: Sheet; answers: { task_id: number; key: string }[] }>(
      `/sheet-compositions/${id}/preview/${edition}`,
    ),
  // Ocena admina przy zadaniu otwartym; null ją usuwa.
  saveAdminPoints: (attemptId: number, taskId: number, points: number | null) =>
    request<SheetResult & { student: string }>(
      `/sheets/${attemptId}/tasks/${taskId}/points`,
      json('PUT', { points }),
    ),
  accounts: () => request<AccountSummary[]>('/accounts'),
  aiUsage: () => request<AiUsage>('/accounts/usage'),
  activity: (first: string, last: string) =>
    request<AccountActivity[]>(`/activity?first=${first}&last=${last}`),
  accountData: (id: number) => request<AccountDetails>(`/accounts/${id}`),
  sendWeeklyTrial: (id: number) =>
    request<{ email: string }>(`/weekly/${id}/trial`, { method: 'POST' }),
  roles: () => request<AccountRoles[]>('/roles'),
  saveRoles: (roles: AccountRoles) => request<void>('/roles', json('PUT', roles)),
  students: () => request<Student[]>('/students'),
  saveStudiedTopics: (id: number, topics: Record<string, string[]>) =>
    request<Pick<Student, 'studied_topics'>>(`/students/${id}/topics`, json('PUT', { topics })),
  briefs: (studentId: number) => request<StudentBriefs>(`/briefs/${studentId}`),
  writeBrief: (studentId: number) =>
    request<StudentBriefs>(`/briefs/${studentId}`, { method: 'POST' }),
  removeBrief: (studentId: number, id: number) =>
    request<StudentBriefs>(`/briefs/${studentId}/${id}`, { method: 'DELETE' }),
}

/** Wszystko, co wiadomo o koncie. Koszty AI w dolarach, „recent” to ostatnie 30 dni. */
export interface AccountSummary {
  id: number
  label: string
  created_at: string
  last_active: string | null
  google: boolean
  is_admin: boolean
  is_tutor: boolean
  tutor: string | null
  exams: string[]
  exam_year: number | null
  target_percent: number | null
  ai_cost: number
  ai_recent_cost: number
  ai_questions: number
  ai_shown_solutions: number
  ai_grades: number
  ai_ratings: number
  ai_good_feedback: number
  ai_bad_feedback: number
  briefs: number
  brief_cost: number
  solutions: number
  recent_solutions: number
  tasks: number
  points: number
  max_points: number
  sheets_started: number
  sheets_finished: number
  exercises: number
  exercises_correct: number
  review_cards: number
  homework: number
}

export type AiKind = 'pytanie' | 'rozwiazanie' | 'ocena' | 'dopytanie' | 'ocena-trudnosci'

/** Zużycie AI jednego konta albo wszystkich razem; koszty w dolarach. */
export interface AiUsage {
  kinds: {
    kind: AiKind
    requests: number
    cost: number
    input_tokens: number
    output_tokens: number
    seconds: number
  }[]
  /** Od najnowszego dnia; tylko dni, w których coś się działo. */
  days: {
    day: string
    requests: number
    cost: number
    solutions: number
    points: number
    max_points: number
  }[]
}

export interface AiRequestRow {
  id: number
  created_at: string
  kind: AiKind
  /** Zadanie z notatki; wtedy task jest pusty. */
  exercise_key: string | null
  task:
    | (Pick<SolvedTask, 'source' | 'year' | 'month' | 'formula' | 'number' | 'subnumber'> & {
        id: number
      })
    | null
  photo: boolean
  text: string | null
  reply: string
  model: string
  input_tokens: number
  output_tokens: number
  cost: number | null
  seconds: number
  feedback: Feedback | null
  feedback_comment: string | null
}

export interface AccountDetails extends AiUsage {
  summary: AccountSummary
  requests: AiRequestRow[]
  solutions: SolvedTask[]
  weeks: WeekReport[]
}

export interface AccountRoles {
  email: string
  /** Nazwa z adresem; przychodzi z listy, przy zapisie niepotrzebna. */
  label?: string
  is_admin: boolean
  is_tutor: boolean
}

export interface Student {
  id: number
  label: string
  /** Kody tematów według egzaminu, np. { 'matura-podstawowa': ['ciagi'] }, a na E8 numery z książki. */
  studied_topics: Record<string, string[]>
}

/** Notatka z rozmów ucznia z Konduktorem, napisana przez model. */
export interface Brief {
  id: number
  created_at: string
  talks: number
  can: string[]
  needs_work: { topic: string; problem: string }[]
  next_step: string
}

export interface StudentBriefs {
  /** Rozmowy, których nie objął jeszcze żaden brief. */
  new_talks: number
  briefs: Brief[]
}

interface SheetOfStudent {
  id: number
  /** Nazwa złożonego zestawu; brak przy arkuszu CKE. */
  title?: string
  student: string
  exam: string
  source: string
  year: number
  month: number
  formula: number
  variant_number: number | null
  tasks: number
  points: number
  max_points: number
}

/** Oddany arkusz ucznia. */
export interface SheetAttempt extends SheetOfStudent {
  finished_at: string
  used_seconds: number
}

/** Arkusz zaczęty i nieoddany; punkty są tylko ze sprawdzonych zadań. */
export interface StartedSheet extends SheetOfStudent {
  started_at: string
  last_at: string
  done: number
  done_points: number
}

/** Jedno rozwiązane zadanie z historii ucznia. */
export interface SolvedTask {
  solved_at: string
  mode: 'arkusz' | 'cwiczenie' | 'losowe' | 'powtorka'
  exam: string
  task_id: number
  topic_name: string
  source: string
  year: number
  month: number
  formula: number
  number: number
  subnumber: number | null
  answer_format: AnswerFormat
  answer: string | null
  answers: string[] | null
  photo: boolean
  chat: boolean
  points: number
  max_points: number
  /** null poza arkuszem. */
  seconds: number | null
}

/** Ocena trudności rozwiązania: wybór ucznia i ocena, która trafiła do FSRS. */
export interface DifficultyRating {
  solution_id: number
  task_id: number
  student: string
  created_at: string
  student_rating: Rating
  rating: Rating
  /** Uzasadnienie AI; null, gdy uczeń nie korzystał z pomocy AI albo model nie odpowiedział. */
  reason: string | null
  /** Najbliższa powtórka zadania u tego ucznia. */
  due: string | null
}

/** Ocena rozwiązania przez AI w aplikacji, do porównania z oceną korepetytora. */
export interface AiGrade {
  id: number
  created_at: string
  task_id: number
  content: string
  max_points: number
  model: string
  /** null, gdy AI nie odczytało rozwiązania. */
  ai_points: number | null
  reading: string
  explanation: string
  text: string | null
  has_image: boolean
  image_file: string | null
  tutor_points: number | null
  feedback: string | null
  feedback_comment: string | null
}

/** Zdjęcie rozwiązania jako adres do <img>; obraz wymaga hasła panelu, więc idzie przez fetch. */
export async function aiGradeImage(id: number): Promise<string> {
  const response = await fetch(`${API_URL}/api/panel/ai/grades/${id}/image`, {
    credentials: 'include',
    headers: authorization(),
  })
  if (!response.ok) throw new Rejected(['nie udało się pobrać zdjęcia'])
  return URL.createObjectURL(await response.blob())
}

export interface SurveyAnswerRow {
  device_id: string
  page: string
  looks: number
  quality: number | null
  trust: number | null
  buying: number
  comment: string | null
  scrolled: number
  seconds: number
  device: 'telefon' | 'tablet' | 'komputer'
  details: {
    model: string | null
    system: string | null
    screen: string
    order: number
    opened_by: 'klik' | 'koniec-strony'
    tried_task: boolean
    blocked_clicks: number
    /** Starsze oceny mają tu odpowiedzi z pierwszej wersji pytania. */
    role?: string | null
  }
  updated_at: string
}

export interface SurveyResults {
  answers: SurveyAnswerRow[]
  podiums: { device_id: string; pages: string[] }[]
}
