import { API_URL } from '@/access'
import { profile } from '@/profile'
import { dropAllProgress } from '@/sheets'

export interface Account {
  email: string
  name: string | null
  has_password: boolean
}

// Komunikat backendu do pokazania pod formularzem. Kod odpowiedzi pozwala stronie dobrać
// przycisk, np. 403 przy logowaniu oznacza konto bez hasła.
export interface Problem {
  message: string
  status: number
}

// Klucz sesji leży w ciasteczku HttpOnly, którego JavaScript nie widzi. credentials: 'include'
// każe przeglądarce dołączać je także wtedy, gdy API stoi pod inną subdomeną.
function send(path: string, init: RequestInit = {}): Promise<Response> {
  return fetch(`${API_URL}/api/account${path}`, {
    ...init,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
  })
}

// null oznacza sukces. Odpowiedź bez listy komunikatów to awaria serwera, a nie problem do
// pokazania pod formularzem.
async function submit(path: string, data: object): Promise<Problem | null> {
  const response = await send(path, { method: 'POST', body: JSON.stringify(data) })
  if (response.ok) return null
  const body = await response.json().catch(() => null)
  if (!Array.isArray(body?.detail)) {
    throw new Error(`backend odpowiedział kodem ${response.status}`)
  }
  return { message: body.detail.join(' '), status: response.status }
}

// Rejestracja tylko wysyła mail z linkiem; konto powstaje po jego kliknięciu (confirmEmail).
export function register(
  email: string,
  password: string,
  acceptedTerms: boolean,
  accessCode: string,
  name = '',
) {
  return submit('/register', {
    email,
    password,
    accepted_terms: acceptedTerms,
    access_code: accessCode,
    name,
  })
}

// Nazwa z adresem, a bez nazwy sam adres, jak w panelu i u korepetytora.
export function accountLabel(account: Pick<Account, 'name' | 'email'>): string {
  return account.name ? `${account.name} (${account.email})` : account.email
}

/** Zwraca zapisaną nazwę: przyciętą albo null, gdy pole było puste. */
export async function changeName(name: string): Promise<string | null> {
  const response = await send('/name', { method: 'PUT', body: JSON.stringify({ name }) })
  if (!response.ok) throw new Error(`backend odpowiedział kodem ${response.status}`)
  return (await response.json()).name
}

export function confirmEmail(key: string) {
  return submit('/confirm', { key })
}

export function logIn(email: string, password: string) {
  return submit('/login', { email, password })
}

// credential to token, który przycisk Google przekazuje stronie po wyborze konta.
// Kod dostępu i zgoda są potrzebne tylko wtedy, gdy Google zakłada nowe konto.
export function logInWithGoogle(credential: string, accessCode = '', acceptedTerms = false) {
  return submit('/google', {
    credential,
    access_code: accessCode,
    accepted_terms: acceptedTerms,
  })
}

export function requestPasswordLink(email: string) {
  return submit('/password-link', { email })
}

export function setPassword(key: string, password: string) {
  return submit('/password', { key, password })
}

// Konto założone przez Google nie ma obecnego hasła, więc current bywa null.
export function changePassword(current: string | null, next: string) {
  return submit('/change-password', { current_password: current, new_password: next })
}

// Na wspólnym komputerze następna osoba nie może zobaczyć profilu ani zaczętego arkusza poprzedniej.
// Arkusz wraca po zalogowaniu, bo jego odpowiedzi są też na serwerze.
function forgetStudent() {
  profile.value = null
  dropAllProgress()
}

export async function logOutEverywhere() {
  const problem = await submit('/logout-everywhere', {})
  if (!problem) forgetStudent()
  return problem
}

// Usunięcie wymaga wpisania adresu konta jako potwierdzenia.
export async function deleteAccount(email: string) {
  const problem = await submit('/delete', { email })
  if (!problem) forgetStudent()
  return problem
}

export async function logOut() {
  await send('/logout', { method: 'POST' })
  forgetStudent()
}

// null oznacza, że nikt nie jest zalogowany.
export async function loadAccount(): Promise<Account | null> {
  const response = await send('')
  if (response.status === 401) return null
  if (!response.ok) throw new Error(`backend odpowiedział kodem ${response.status}`)
  return response.json()
}
