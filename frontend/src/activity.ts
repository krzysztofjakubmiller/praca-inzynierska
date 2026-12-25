export interface Visit {
  start: string
  end: string
  tasks: number
}

export interface ActivityDay {
  day: string
  minutes: number
  tasks: number
  correct: number
  visits: Visit[]
}

/** Kiedy ktoś był w aplikacji i ile zadań zrobił w wybranych dniach. */
export interface AccountActivity {
  id: number
  label: string
  /** Początek ostatnich 10 minut, w których korzystał z aplikacji, także poza wybranymi dniami. */
  last_seen: string | null
  minutes: number
  tasks: number
  correct: number
  days: ActivityDay[]
}

const MINUTE = 60_000
// Obecność zapisuje się co 10 minut, więc starszy wpis znaczy, że kogoś już nie ma.
const ONLINE_MINUTES = 20

export function isoDay(date: Date): string {
  const month = String(date.getMonth() + 1).padStart(2, '0')
  return `${date.getFullYear()}-${month}-${String(date.getDate()).padStart(2, '0')}`
}

export function daysBack(days: number, now = new Date()): string {
  return isoDay(new Date(now.getFullYear(), now.getMonth(), now.getDate() - days))
}

export function lastSeen(moment: string | null, now = new Date()): string {
  if (moment === null) return 'jeszcze nigdy'
  const seen = new Date(moment)
  if (now.getTime() - seen.getTime() < ONLINE_MINUTES * MINUTE) return 'teraz w aplikacji'
  const time = seen.toLocaleTimeString('pl-PL', { hour: '2-digit', minute: '2-digit' })
  if (isoDay(seen) === isoDay(now)) return `dziś, ${time}`
  if (isoDay(seen) === daysBack(1, now)) return `wczoraj, ${time}`
  return `${seen.toLocaleDateString('pl-PL', { day: 'numeric', month: 'long' })}, ${time}`
}

export function duration(minutes: number): string {
  const hours = Math.floor(minutes / 60)
  if (hours === 0) return `${minutes} min`
  return minutes % 60 === 0 ? `${hours} h` : `${hours} h ${minutes % 60} min`
}
