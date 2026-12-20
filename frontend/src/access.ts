// Lokalnie pusty, bo serwer deweloperski Vite przekazuje /api do backendu. Na serwerze backend
// stoi pod osobną subdomeną, więc adres przychodzi ze zmiennej ustawianej przy buildzie.
export const API_URL = import.meta.env.VITE_API_URL ?? ''

// Hasło panelu właściciela, zapamiętane w przeglądarce.
const STORAGE_KEY = 'haslo-panelu'

export function savedPassword(): string | null {
  return localStorage.getItem(STORAGE_KEY)
}

export function forgetPassword() {
  localStorage.removeItem(STORAGE_KEY)
}

export function authorization(): Record<string, string> {
  return { Authorization: `Bearer ${savedPassword() ?? ''}` }
}

// Zapamiętuje hasło tylko wtedy, gdy backend je przyjął, i zwraca null. Inaczej zwraca powód:
// złe hasło albo konto bez roli administratora.
export async function tryPassword(password: string): Promise<string | null> {
  const response = await fetch(`${API_URL}/api/panel/access`, {
    credentials: 'include',
    headers: { Authorization: `Bearer ${password}` },
  })
  if (response.status === 401 || response.status === 403) {
    const body = await response.json()
    return body.detail.join(' ')
  }
  if (!response.ok) throw new Error(`backend odpowiedział kodem ${response.status}`)
  localStorage.setItem(STORAGE_KEY, password)
  return null
}
