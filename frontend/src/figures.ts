// Format rysunków odpowiada klasom w backend/app/figures.py.

export interface Interval {
  /** Brak końca (null) to przedział do brzegu osi. */
  from?: number | null
  to?: number | null
  from_closed?: boolean
  to_closed?: boolean
}

export interface NumberLineFigure {
  type: 'os-liczbowa'
  labels?: number[]
  intervals?: Interval[]
  /** Kropki, także między kreskami, z podpisem pod osią i literą nad osią. */
  points?: { at: number; label?: string | null; name?: string | null }[]
  /** Podpisy pod kreskami zamiast liczb, np. litery. */
  marks?: { at: number; label: string }[]
  /** Litera przy grocie; pusta to oś bez litery. */
  x_name?: string
  /** Odstęp między kreskami; kreski leżą na podpisanych liczbach. */
  step?: number
}

export type Point = [number, number]

/** Tekst jak treść zadania, wzory w $...$; at to środek napisu. */
export interface FigureText {
  text: string
  at: Point
  /** Ile razy większy od zwykłego napisu. */
  size?: number
}

interface GraphEnds {
  from?: number | null
  to?: number | null
  /** Kółko na końcu fragmentu: true pełne, false puste, brak pola to brak kółka. */
  from_closed?: boolean | null
  to_closed?: boolean | null
}

/** Wykres przechodzący przez podane punkty: prosta przez 2, parabola przez 3. */
interface ThroughGraph extends GraphEnds {
  kind: 'liniowa' | 'kwadratowa'
  through: Point[]
}

/** Wykres ze wzoru; łamaną dopisuje backend przy wysyłaniu zadania do przeglądarki. */
interface FormulaGraph extends GraphEnds {
  kind: 'wzor'
  formula: string
  points: Point[]
}

export type Graph = ThroughGraph | FormulaGraph

export interface CoordinatePlaneFigure {
  type: 'uklad-wspolrzednych'
  x: Point
  y: Point
  x_step?: number
  y_step?: number
  grid?: boolean
  axes?: boolean
  x_name?: string
  y_name?: string
  x_labels?: number[] | null
  y_labels?: number[] | null
  graphs?: Graph[]
  circles?: { center: Point; radius: number }[]
  segments?: { from: Point; to: Point; dashed?: boolean; bold?: boolean }[]
  points?: Point[]
  angles?: { vertex: Point; from: Point; to: Point; radius?: number }[]
  texts?: FigureText[]
}

export interface PlaneFigure {
  type: 'figura'
  points: Record<string, Point>
  /** Kratka co 1 między dwoma rogami, pod całym rysunkiem. */
  grid?: { from: Point; to: Point } | null
  names?: string[]
  polygons?: {
    points: string[]
    fill?: boolean | 'niebieski' | 'zolty' | 'tlo'
    dashed?: boolean
    outline?: boolean
  }[]
  segments?: {
    from: string
    to: string
    dashed?: boolean
    label?: string | null
    arrow?: boolean
    bold?: boolean
  }[]
  dimensions?: { from: Point; to: Point; label?: string | null }[]
  angles?: {
    vertex: string
    from: string
    to: string
    label?: string | null
    right?: boolean
    fill?: boolean
    arcs?: 1 | 2
  }[]
  circles?: {
    center: string
    radius: number
    radius_y?: number | null
    dashed?: boolean
    back_dashed?: boolean
    fill?: boolean
  }[]
  dots?: string[]
  texts?: FigureText[]
}

export interface SolidPoint {
  /** Środek podanych punktów. */
  midpoint?: string[] | null
  /** Punkt na okręgu dolnej (base) albo górnej (top) podstawy, kąt w stopniach, 270 z przodu. */
  base?: number | null
  top?: number | null
}

export interface SolidFigure {
  type: 'bryla'
  solid: 'prostopadloscian' | 'graniastoslup' | 'ostroslup' | 'walec' | 'stozek' | 'kula'
  n?: number | null
  a?: number | null
  b?: number | null
  h?: number | null
  r?: number | null
  names?: string[]
  points?: Record<string, SolidPoint>
  edge_labels?: { from: string; to: string; label: string }[]
  segments?: PlaneFigure['segments']
  polygons?: PlaneFigure['polygons']
  angles?: PlaneFigure['angles']
  dots?: string[]
}

export interface BarChartFigure {
  type: 'diagram-slupkowy'
  categories: string[]
  charts: { title?: string | null; values: number[] }[]
  grouped?: boolean
  x_label?: string | null
  y_label?: string | null
  y_max?: number | null
  y_step?: number | null
  y_minor_step?: number | null
  y_min?: number | null
  horizontal?: boolean
  show_values?: boolean
}

export interface PieChartFigure {
  type: 'diagram-kolowy'
  title?: string | null
  slices: { value: number; label?: string | null; legend?: string | null }[]
}

/** Komórka to sam tekst albo tekst zajmujący kilka kolumn. */
export type TableCell = string | { text: string; colspan?: number }

export interface TableFigure {
  type: 'tabela'
  rows: TableCell[][]
  header_rows?: number
}

export interface UnknownFigure {
  type: 'nieznany'
}

/** Kilka rysunków obok siebie, z podpisami pod nimi w tej samej kolejności. */
export interface SideBySideFigure {
  type: 'obok'
  figures: Figure[]
  captions?: string[] | null
}

export type Figure =
  | NumberLineFigure
  | CoordinatePlaneFigure
  | PlaneFigure
  | SolidFigure
  | BarChartFigure
  | PieChartFigure
  | TableFigure
  | SideBySideFigure
  | UnknownFigure

/** Klucz content to rysunek pod treścią, etykieta wariantu to rysunek w tym wariancie. */
export type Figures = Record<string, Figure>

// Na arkuszach CKE oś wystaje o kilka kresek po obu stronach skrajnych liczb. Zakresu od Gemini
// nie bierzemy, bo liczy kreski niedokładnie i oś wychodzi niesymetryczna.
const MARGIN = 3

// Kreska, od której liczymy pozostałe co step.
function numberLineOrigin(figure: NumberLineFigure): number {
  return figure.labels?.[0] ?? figure.marks?.[0]?.at ?? 0
}

function numberLineValues(figure: NumberLineFigure): number[] {
  const ends = (figure.intervals ?? []).flatMap((interval) => [interval.from, interval.to])
  const dots = [...(figure.points ?? []), ...(figure.marks ?? [])].map((point) => point.at)
  return [...(figure.labels ?? []), ...ends, ...dots].filter((value) => typeof value === 'number')
}

export interface Range {
  min: number
  max: number
}

// Osie z jednego zadania (np. warianty A–D) rysujemy we wspólnym zakresie, żeby leżały równo
// jedna pod drugą i miały podpisy tej samej wielkości.
export function numberLineRange(figures: Figure[]): Range {
  const lines = figures.filter((figure) => figure.type === 'os-liczbowa')
  const values = lines.flatMap(numberLineValues)
  // Oś bez liczb odrzuca backend; zakres wokół zera tylko na czas poprawiania JSON-a w panelu.
  if (!values.length) return { min: -MARGIN, max: MARGIN }
  // Osie z jednego zadania mają te same kreski, więc odstęp i początek bierzemy z pierwszej.
  const step = lines[0]!.step ?? 1
  const origin = numberLineOrigin(lines[0]!)
  // Kropka może leżeć między kreskami, a zakres zaczyna się i kończy na kresce.
  const tick = (value: number) => (value - origin) / step
  return {
    min: origin + (Math.floor(Math.min(...values.map(tick))) - MARGIN) * step,
    max: origin + (Math.ceil(Math.max(...values.map(tick))) + MARGIN) * step,
  }
}

/** Odcinek na ekranie; odcinek o równych końcach to pojedynczy punkt, np. inny napis. */
export type Line = [Point, Point]

export function closestPoint(point: Point, [from, to]: Line): Point {
  const dx = to[0] - from[0]
  const dy = to[1] - from[1]
  const lengthSquared = dx * dx + dy * dy
  const along = lengthSquared
    ? ((point[0] - from[0]) * dx + (point[1] - from[1]) * dy) / lengthSquared
    : 0
  const t = Math.max(0, Math.min(1, along))
  return [from[0] + t * dx, from[1] + t * dy]
}

export function distanceToLine(point: Point, line: Line): number {
  const [x, y] = closestPoint(point, line)
  return Math.hypot(point[0] - x, point[1] - y)
}

export const clearance = (point: Point, lines: Line[]) =>
  Math.min(...lines.map((line) => distanceToLine(point, line)))

/** Prostokąt zajęty przez napis: środek i połowy wymiarów. */
export type Box = { at: Point; halfWidth: number; halfHeight: number }

// Znak mówi, po której stronie prostej przez odcinek leży punkt.
const sideOf = (point: Point, [from, to]: Line) =>
  Math.sign((to[0] - from[0]) * (point[1] - from[1]) - (to[1] - from[1]) * (point[0] - from[0]))

export const linesCross = (first: Line, second: Line) =>
  sideOf(first[0], second) * sideOf(first[1], second) < 0 &&
  sideOf(second[0], first) * sideOf(second[1], first) < 0

// Odległość odcinka od prostokąta napisu, równa 0, gdy odcinek go przecina albo leży w środku.
export function distanceToBox(line: Line, { at, halfWidth, halfHeight }: Box): number {
  const [left, right] = [at[0] - halfWidth, at[0] + halfWidth]
  const [top, bottom] = [at[1] - halfHeight, at[1] + halfHeight]
  const corners: Point[] = [
    [left, top],
    [right, top],
    [right, bottom],
    [left, bottom],
  ]
  const sides = corners.map((corner, index): Line => [corner, corners[(index + 1) % 4]!])
  const inside = ([x, y]: Point) => x >= left && x <= right && y >= top && y <= bottom
  if (line.some(inside) || sides.some((side) => linesCross(side, line))) return 0
  return Math.min(
    ...corners.map((corner) => distanceToLine(corner, line)),
    ...sides.flatMap((side) => line.map((end) => distanceToLine(end, side))),
  )
}

// Spośród miejsc na napis bierze to, które leży najdalej od wszystkich linii, żeby napis nie
// wchodził na żadną z nich. Przy prawie równej odległości wygrywa wcześniejsze na liście.
export function clearestSpot(candidates: Point[], lines: Line[]): Point {
  let best = candidates[0]!
  let bestClearance = -1
  for (const candidate of candidates) {
    const free = clearance(candidate, lines)
    if (free > bestClearance + 0.5) {
      best = candidate
      bestClearance = free
    }
  }
  return best
}

// Kąt, pod którym przy punkcie jest najwięcej miejsca: środek najszerszej przerwy między liniami
// wychodzącymi z punktu. Przy równych przerwach wygrywa ta po zewnętrznej stronie rysunku.
export function emptyDirection(point: Point, center: Point, lines: Line[]): number {
  const outward = Math.atan2(point[1] - center[1], point[0] - center[0]) || 0
  const arms = lines
    .filter((line) => distanceToLine(point, line) < 1)
    .flat()
    .filter((end) => Math.hypot(end[0] - point[0], end[1] - point[1]) > 3)
    .map((end) => Math.atan2(end[1] - point[1], end[0] - point[0]))
    .sort((a, b) => a - b)
  if (!arms.length) return outward
  const gaps = arms.map((from, index) => {
    const width = (arms[index + 1] ?? arms[0]! + 2 * Math.PI) - from
    return { width, middle: from + width / 2 }
  })
  const widest = Math.max(...gaps.map((gap) => gap.width))
  const open = gaps.filter((gap) => gap.width > widest - 0.1)
  open.sort((a, b) => Math.cos(b.middle - outward) - Math.cos(a.middle - outward))
  return open[0]!.middle
}

// Miejsca dookoła punktu, od kierunku start na przemian w obie strony.
export function spotsAround(point: Point, start: number, distance: number): Point[] {
  return Array.from({ length: 24 }, (_, index) => {
    const turn = Math.ceil(index / 2) * (index % 2 ? 1 : -1)
    const angle = start + (turn * Math.PI) / 12
    return [point[0] + Math.cos(angle) * distance, point[1] + Math.sin(angle) * distance]
  })
}

// Miejsca po obu stronach odcinka: najpierw przy środku od strony zewnętrznej rysunku,
// potem bliżej końców.
export function spotsBeside(from: Point, to: Point, center: Point, distance: number): Point[] {
  const length = Math.hypot(to[0] - from[0], to[1] - from[1]) || 1
  let normal: Point = [-(to[1] - from[1]) / length, (to[0] - from[0]) / length]
  const middle: Point = [(from[0] + to[0]) / 2, (from[1] + to[1]) / 2]
  const outward = (middle[0] - center[0]) * normal[0] + (middle[1] - center[1]) * normal[1]
  if (outward < 0) normal = [-normal[0], -normal[1]]
  return [0.5, 0.35, 0.65, 0.2, 0.8].flatMap((t) => {
    const x = from[0] + (to[0] - from[0]) * t
    const y = from[1] + (to[1] - from[1]) * t
    return [1, -1].map((side): Point => [
      x + side * normal[0] * distance,
      y + side * normal[1] * distance,
    ])
  })
}

export function centerOf(points: Point[]): Point {
  const sum = points.reduce((total, point) => [total[0] + point[0], total[1] + point[1]], [0, 0])
  return [sum[0] / points.length, sum[1] / points.length]
}

// Wielomian przechodzący przez podane punkty (wzór interpolacyjny Lagrange'a): przez 2 punkty
// to prosta, przez 3 parabola. Dzięki temu wzoru nie trzeba odczytywać z rysunku.
export function throughPoints(points: Point[]): (x: number) => number {
  return (x) =>
    points.reduce(
      (sum, [xi, yi], i) =>
        sum +
        yi *
          points.reduce(
            (product, [xj], j) => (j === i ? product : (product * (x - xj)) / (xi - xj)),
            1,
          ),
      0,
    )
}

export interface PlaneSpan {
  x: number
  y: number
}

// Układy z jednego zadania (np. warianty A–D) mają kratkę tej samej wielkości: krótszy zakres
// jest dociągany do najdłuższego.
export function coordinatePlaneSpan(figures: Figure[]): PlaneSpan {
  const planes = figures.filter((figure) => figure.type === 'uklad-wspolrzednych')
  return {
    x: Math.max(0, ...planes.map((plane) => plane.x[1] - plane.x[0])),
    y: Math.max(0, ...planes.map((plane) => plane.y[1] - plane.y[0])),
  }
}
