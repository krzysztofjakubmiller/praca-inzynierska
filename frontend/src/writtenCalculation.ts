// Losowane przykłady na działania pisemne. Liczba to cyfry zapisane jako liczba całkowita i liczba
// miejsc po przecinku (3,14 to value 314 i places 2), bo na ułamkach w JavaScripcie 0,1 + 0,2 nie
// daje dokładnie 0,3.
export interface Decimal {
  value: number
  places: number
}

export type Operator = '+' | '−' | '·' | ':'

export interface Calculation {
  operator: Operator
  numbers: Decimal[]
}

export type Random = () => number

const PERIOD_LIMIT = 2

const groupDigits = (digits: string) =>
  digits.length < 5 ? digits : digits.replace(/\B(?=(\d{3})+$)/g, '\u00a0')

export function formatNumber({ value, places }: Decimal): string {
  const digits = String(value).padStart(places + 1, '0')
  const whole = groupDigits(digits.slice(0, digits.length - places))
  const fraction = digits.slice(digits.length - places).replace(/0+$/, '')
  return places && fraction ? `${whole},${fraction}` : whole
}

export const formatCalculation = ({ operator, numbers }: Calculation) =>
  numbers.map(formatNumber).join(` ${operator} `)

const scaled = ({ value, places }: Decimal, to: number) => value * 10 ** (to - places)

// Dzielenie jak pod kreską: gdy reszta się powtórzy, cyfry od jej pierwszego wystąpienia tworzą okres.
function divide(dividend: number, divisor: number) {
  const digits: number[] = []
  const positions = new Map<number, number>()
  let rest = dividend % divisor
  while (rest && !positions.has(rest)) {
    positions.set(rest, digits.length)
    digits.push(Math.floor((rest * 10) / divisor))
    rest = (rest * 10) % divisor
  }
  const start = rest ? positions.get(rest)! : digits.length
  return {
    whole: Math.floor(dividend / divisor),
    fixed: digits.slice(0, start).join(''),
    period: digits.slice(start).join(''),
  }
}

function quotient([a, b]: Decimal[]) {
  const places = Math.max(a!.places, b!.places)
  return divide(scaled(a!, places), scaled(b!, places))
}

export function solve({ operator, numbers }: Calculation): string {
  if (operator === ':') {
    const { whole, fixed, period } = quotient(numbers)
    const fraction = fixed + (period && `(${period})`)
    return groupDigits(String(whole)) + (fraction && `,${fraction}`)
  }
  if (operator === '·') {
    return formatNumber({
      value: numbers.reduce((product, number) => product * number.value, 1),
      places: numbers.reduce((sum, number) => sum + number.places, 0),
    })
  }
  const places = Math.max(...numbers.map((number) => number.places))
  const [first, ...others] = numbers.map((number) => scaled(number, places))
  const rest = others.reduce((sum, value) => sum + value, 0)
  return formatNumber({ value: operator === '+' ? first! + rest : first! - rest, places })
}

// Wynik ucznia jako ułamek zwykły: dzięki temu 12,50 to to samo co 12,5, a 0,(33) to samo co 0,(3).
function readFraction(text: string): [bigint, bigint] | null {
  const match = /^(\d+)(?:,(\d*)(?:\((\d+)\))?)?$/.exec(text.replace(/\s/g, '').replace('.', ','))
  if (!match || match[0].endsWith(',')) return null
  const [, whole, fixed = '', period = ''] = match
  const shift = 10n ** BigInt(fixed.length)
  const before = BigInt(whole + fixed)
  if (!period) return [before, shift]
  return [BigInt(whole + fixed + period) - before, shift * (10n ** BigInt(period.length) - 1n)]
}

/** null, gdy wpisu nie da się odczytać jako liczby. */
export function isCorrect(calculation: Calculation, answer: string): boolean | null {
  const given = readFraction(answer)
  if (!given) return null
  const expected = readFraction(solve(calculation))!
  return given[0] * expected[1] === expected[0] * given[1]
}

const between = (random: Random, min: number, max: number) =>
  min + Math.floor(random() * (max - min + 1))

const pick = <T>(random: Random, items: T[]) => items[between(random, 0, items.length - 1)]!

function until<T>(make: () => T, fits: (made: T) => boolean): T {
  for (;;) {
    const made = make()
    if (fits(made)) return made
  }
}

// Kształt liczby: ile cyfr przed przecinkiem i ile po nim.
type Shape = [number, number]

// Ułamek nie kończy się zerem, bo wtedy miałby mniej miejsc po przecinku, niż mówi kształt.
function withShape(random: Random, [whole, places]: Shape): Decimal {
  const min = whole ? 10 ** (whole + places - 1) : 2
  const value = until(
    () => between(random, min, 10 ** (whole + places) - 1),
    (made) => !places || made % 10 > 0,
  )
  return { value, places }
}

const natural = (value: number): Decimal => ({ value, places: 0 })
const digitAt = (value: number, position: number) => Math.floor(value / 10 ** position) % 10

// Czy w którejś kolumnie trzeba przenieść (dodawanie) albo pożyczyć (odejmowanie).
function crossesColumn({ operator, numbers }: Calculation): boolean {
  const places = Math.max(...numbers.map((number) => number.places))
  const values = numbers.map((number) => scaled(number, places))
  return [0, 1, 2, 3, 4, 5].some((position) => {
    const [first, ...others] = values.map((value) => digitAt(value, position))
    const rest = others.reduce((sum, digit) => sum + digit, 0)
    return operator === '+' ? first! + rest > 9 : first! < rest
  })
}

type Kind = (random: Random) => Calculation

const adding =
  (...shapes: Shape[]): Kind =>
  (random) =>
    until(
      () => ({ operator: '+', numbers: shapes.map((shape) => withShape(random, shape)) }),
      crossesColumn,
    )

const isPositive = ({ numbers }: Calculation) => scaled(numbers[0]!, 3) > scaled(numbers[1]!, 3)

const subtracting =
  (from: Shape, what: Shape): Kind =>
  (random) =>
    until(
      () => ({ operator: '−', numbers: [withShape(random, from), withShape(random, what)] }),
      (made) => isPositive(made) && crossesColumn(made),
    )

// Pożyczanie przez zera, np. 40 006 − 9643.
const subtractingFromZeros: Kind = (random) => {
  const size = between(random, 3, 5)
  const from = between(random, 1, 9) * 10 ** size + between(random, 0, 9)
  return {
    operator: '−',
    numbers: [natural(from), natural(between(random, 10 ** (size - 1), 10 ** size - 1))],
  }
}

// Bliskie liczby, z wynikiem mniejszym od 1.
const subtractingClose: Kind = (random) => {
  const what = withShape(random, [2, 3])
  return {
    operator: '−',
    numbers: [{ value: what.value + between(random, 101, 999), places: 3 }, what],
  }
}

const multiplying =
  (first: Shape, second: Shape): Kind =>
  (random) => ({
    operator: '·',
    numbers: [
      withShape(random, first),
      until(
        () => withShape(random, second),
        ({ value }) => value > 2 && value % 10 > 0,
      ),
    ],
  })

const multiplyingByZeroInside =
  (first: Shape): Kind =>
  (random) => ({
    operator: '·',
    numbers: [
      withShape(random, first),
      natural(between(random, 1, 9) * 100 + between(random, 1, 9)),
    ],
  })

const multiplyingRound: Kind = (random) => ({
  operator: '·',
  numbers: [0, 1].map(() => natural(between(random, 12, 99) * 10 ** between(random, 1, 2))),
})

const multiplyingByTens =
  (first: Shape): Kind =>
  (random) => ({
    operator: '·',
    numbers: [withShape(random, first), natural(between(random, 2, 25) * 10)],
  })

// Dzielną liczę z wyniku i dzielnika, więc dzielenie zawsze się kończy.
const dividing =
  (result: Shape, divisor: Shape): Kind =>
  (random) => {
    const by = until(
      () => withShape(random, divisor),
      ({ value }) => value > 2 && value % 10 > 0,
    )
    const { value, places } = withShape(random, result)
    return {
      operator: ':',
      numbers: [{ value: value * by.value, places: places + by.places }, by],
    }
  }

// Wynik z zerem w środku, np. 4824 : 24 = 201.
const dividingToZeroInside: Kind = (random) => {
  const by = between(random, 3, 49)
  const result = between(random, 1, 9) * 100 + between(random, 1, 9)
  return { operator: ':', numbers: [natural(result * by), natural(by)] }
}

// Dwie liczby naturalne z dopisywaniem zer, np. 7 : 8.
const dividingWithAddedZeros: Kind = (random) => {
  const by = pick(random, [4, 8, 16, 20, 25, 40])
  const what = until(
    () => between(random, 3, 60),
    (value) => value % by > 0,
  )
  return { operator: ':', numbers: [natural(what), natural(by)] }
}

const dividingToPeriod =
  (what: Shape, divisor: Shape): Kind =>
  (random) =>
    until(
      () => ({ operator: ':', numbers: [withShape(random, what), withShape(random, divisor)] }),
      ({ numbers }) => {
        const { fixed, period } = quotient(numbers)
        return period.length > 0 && period.length <= PERIOD_LIMIT && fixed.length <= 3
      },
    )

export interface Section {
  id: string
  title: string
  group: string
  kinds: Kind[]
}

export const SECTIONS: Section[] = [
  {
    id: 'A',
    group: 'Dodawanie',
    title: 'naturalne',
    kinds: [
      adding([4, 0], [4, 0]),
      adding([5, 0], [4, 0]),
      adding([5, 0], [5, 0]),
      adding([6, 0], [5, 0]),
      adding([6, 0], [6, 0]),
      adding([5, 0], [4, 0], [5, 0]),
      adding([5, 0], [3, 0], [4, 0]),
    ],
  },
  {
    id: 'B',
    group: 'Dodawanie',
    title: 'dziesiętne',
    kinds: [
      adding([1, 1], [1, 3]),
      adding([2, 3], [1, 1]),
      adding([2, 2], [2, 1]),
      adding([3, 1], [2, 3]),
      adding([3, 3], [2, 1]),
      adding([2, 1], [2, 0]),
      adding([3, 0], [3, 3]),
      adding([2, 2], [1, 3], [2, 1]),
      adding([2, 1], [2, 2], [2, 0]),
    ],
  },
  {
    id: 'C',
    group: 'Odejmowanie',
    title: 'naturalne',
    kinds: [
      subtracting([4, 0], [4, 0]),
      subtracting([5, 0], [5, 0]),
      subtracting([6, 0], [6, 0]),
      subtracting([5, 0], [4, 0]),
      subtractingFromZeros,
      subtractingFromZeros,
    ],
  },
  {
    id: 'D',
    group: 'Odejmowanie',
    title: 'dziesiętne',
    kinds: [
      subtracting([2, 1], [2, 2]),
      subtracting([2, 1], [1, 3]),
      subtracting([2, 3], [2, 1]),
      subtracting([3, 2], [3, 3]),
      subtracting([3, 1], [2, 3]),
      subtracting([2, 0], [1, 2]),
      subtracting([3, 0], [2, 3]),
      subtractingClose,
    ],
  },
  {
    id: 'E',
    group: 'Mnożenie',
    title: 'naturalne',
    kinds: [
      multiplying([4, 0], [1, 0]),
      multiplying([3, 0], [2, 0]),
      multiplying([4, 0], [2, 0]),
      multiplying([3, 0], [3, 0]),
      multiplyingByZeroInside([3, 0]),
      multiplyingRound,
    ],
  },
  {
    id: 'F',
    group: 'Mnożenie',
    title: 'dziesiętna razy naturalna',
    kinds: [
      multiplying([2, 1], [1, 0]),
      multiplying([2, 3], [1, 0]),
      multiplying([2, 2], [2, 0]),
      multiplying([2, 3], [2, 0]),
      multiplyingByTens([2, 2]),
      multiplying([2, 1], [3, 0]),
      multiplyingByZeroInside([2, 2]),
    ],
  },
  {
    id: 'G',
    group: 'Mnożenie',
    title: 'dziesiętne',
    kinds: [
      multiplying([2, 1], [1, 1]),
      multiplying([1, 2], [1, 1]),
      multiplying([2, 2], [1, 1]),
      multiplying([2, 1], [0, 2]),
      multiplying([1, 2], [1, 2]),
      multiplying([0, 2], [0, 1]),
      multiplying([0, 3], [0, 2]),
    ],
  },
  {
    id: 'H',
    group: 'Dzielenie',
    title: 'naturalne',
    kinds: [
      dividing([3, 0], [1, 0]),
      dividing([4, 0], [1, 0]),
      dividing([3, 0], [2, 0]),
      dividing([3, 0], [2, 0]),
      dividing([2, 0], [3, 0]),
      dividing([2, 0], [3, 0]),
      dividingToZeroInside,
      dividingToPeriod([4, 0], [2, 0]),
    ],
  },
  {
    id: 'I',
    group: 'Dzielenie',
    title: 'dziesiętna przez naturalną',
    kinds: [
      dividing([2, 1], [1, 0]),
      dividing([2, 3], [1, 0]),
      dividing([2, 1], [2, 0]),
      dividing([2, 2], [2, 0]),
      dividingWithAddedZeros,
      dividingToPeriod([2, 1], [1, 0]),
      dividingToPeriod([2, 2], [2, 0]),
    ],
  },
  {
    id: 'J',
    group: 'Dzielenie',
    title: 'przez dziesiętną',
    kinds: [
      dividing([2, 0], [1, 1]),
      dividing([2, 0], [0, 2]),
      dividing([2, 0], [0, 3]),
      dividing([2, 1], [1, 1]),
      dividing([2, 1], [0, 2]),
      dividingToPeriod([2, 1], [0, 1]),
      dividingToPeriod([2, 0], [0, 2]),
    ],
  },
]

export const drawCalculation = (section: Section, random: Random = Math.random) =>
  pick(random, section.kinds)(random)
