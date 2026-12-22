// Fiszki z tabliczką mnożenia. Przy każdym działaniu zapisana jest liczba pomyłek do odrobienia:
// zły wynik ją zwiększa, dobry zmniejsza, a im jest większa, tym częściej działanie wraca.
export interface Fact {
  a: number
  b: number
}

export type Misses = Record<string, number>

const KEY = 'tabliczka-mnozenia'
const SIZE = 10
const MOST_MISSES = 3
const MISS_WEIGHT = 6

export const factKey = ({ a, b }: Fact) => `${Math.min(a, b)}·${Math.max(a, b)}`

const FACTS: Fact[] = Array.from({ length: SIZE * SIZE }, (_, index) => ({
  a: Math.floor(index / SIZE) + 1,
  b: (index % SIZE) + 1,
}))

export function nextFact(misses: Misses, previous?: Fact, random = Math.random): Fact {
  const facts = FACTS.filter((fact) => !previous || factKey(fact) !== factKey(previous))
  const weights = facts.map((fact) => 1 + MISS_WEIGHT * (misses[factKey(fact)] ?? 0))
  let left = random() * weights.reduce((sum, weight) => sum + weight, 0)
  return facts[weights.findIndex((weight) => (left -= weight) < 0)]!
}

export function afterAnswer(misses: Misses, fact: Fact, correct: boolean): Misses {
  const key = factKey(fact)
  const count = Math.min(MOST_MISSES, (misses[key] ?? 0) + (correct ? -1 : 1))
  const { [key]: _, ...others } = misses
  return count > 0 ? { ...others, [key]: count } : others
}

export function savedMisses(): Misses {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '{}')
  } catch {
    return {}
  }
}

export function saveMisses(misses: Misses) {
  try {
    localStorage.setItem(KEY, JSON.stringify(misses))
  } catch {
    // Bez zapisu pomyłki znikną po zamknięciu strony.
  }
}
