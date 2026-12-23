// Tabliczka mnożenia. Przy każdym działaniu zapisana jest liczba pomyłek do odrobienia:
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

// Talia fiszek ma każde działanie raz, a kolejność czynników jest losowa: raz 7 · 8, raz 8 · 7.
export function newDeck(random = Math.random): Fact[] {
  const facts = FACTS.filter(({ a, b }) => a <= b)
  return shuffled(
    facts.map(({ a, b }) => (random() < 0.5 ? { a, b } : { a: b, b: a })),
    random,
  )
}

export function shuffled<T>(items: T[], random = Math.random): T[] {
  const result = [...items]
  for (let last = result.length - 1; last > 0; last--) {
    const drawn = Math.floor(random() * (last + 1))
    ;[result[last], result[drawn]] = [result[drawn]!, result[last]!]
  }
  return result
}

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
