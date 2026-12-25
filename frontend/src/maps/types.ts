import type { Exam } from '@/config/exams'

/** Trudność tematu wyznacza kształt stacji: 0 koło, 1 trójkąt, 2 kwadrat, 3 pięciokąt. */
export type Difficulty = 0 | 1 | 2 | 3

export interface Station {
  name: string
  /** Nazwa na mapę, gdy pełna jest za długa. Pełna zostaje w panelu stacji. */
  shortName?: string
  /** Skrót na mapę w bardzo wąskim oknie, gdy inaczej nazwy się nie mieszczą. */
  narrowName?: string
  difficulty: Difficulty
  /** Jedno albo dwa zdania o temacie, zrozumiałe dla ucznia; pokazuje je panel stacji. */
  description: string
}

/** Miejsce koloru w palecie linii, od najmocniejszego. */
export type LineColor = 1 | 2 | 3 | 4 | 5 | 6

export interface Line<Id extends string> {
  id: string
  name: string
  color: LineColor
  /** Stacje w kolejności na linii; sąsiednie łączy odcinek. */
  stations: readonly Id[]
}

export interface MapGraph<Id extends string> {
  stations: Readonly<Record<Id, Station>>
  /** Kolejność linii wyznacza też kolejność tematów w widoku listy. */
  lines: readonly Line<Id>[]
  /** Temat proponowany uczniowi, który jeszcze żadnego nie zaczął. */
  start: Id
  /** Stacje w kolejności nauki: najpierw to, czego potrzebują następne. */
  studyOrder: readonly Id[]
  /** Najłatwiejsze stacje na „Byle zdać”, od tych, które dają najwięcej punktów za mało nauki. */
  easyOrder?: readonly Id[]
}

/**
 * Punkt siatki mapy pionowej: x to kolumna od lewej, y to wiersz od góry.
 * Mapa pozioma powstaje z tych samych punktów przez obrót.
 */
export interface GridPoint {
  x: number
  y: number
}

export type LabelSide =
  'right' | 'left' | 'above' | 'below' | 'above-right' | 'above-left' | 'below-right' | 'below-left'

export interface MapLayout<Id extends string> {
  points: Readonly<Record<Id, GridPoint>>
  /**
   * Osobny układ mapy poziomej, gdy obrócony pionowy wygląda na szerokim ekranie gorzej.
   * Punkty są w tej samej siatce co pionowe i też są obracane.
   */
  landscapePoints?: Readonly<Record<Id, GridPoint>>
  /** Ręczne miejsce etykiety dla stacji, przy której automat wybiera brzydko. */
  labels?: Partial<Record<Id, { portrait?: LabelSide; landscape?: LabelSide }>>
}

/** Odręczny rysunek w tle mapy, w kolorze linii swojego tematu. */
export interface Sketch<Id extends string> {
  station: Id
  /** Nazwa rysunku w MapSketch.vue. Ten sam temat ma inny rysunek na każdej maturze. */
  drawing: string
  /** Wymiary w jednostkach rysunku, przed powiększeniem. */
  width: number
  height: number
  /**
   * Środek rysunku w punktach siatki mapy pionowej, osobno dla obu orientacji, bo po obrocie
   * wolne miejsca są gdzie indziej. Ułamki wypadają między stacjami.
   */
  portrait: GridPoint
  landscape: GridPoint
  /** Lekki obrót w stopniach, żeby rysunki nie stały jak od linijki. */
  tilt: number
}

export interface TopicMap<Id extends string = string> {
  examId: Exam['id']
  graph: MapGraph<Id>
  layout: MapLayout<Id>
  sketches?: readonly Sketch<Id>[]
}

export interface TopicProgress {
  /** Wszystkie zadania tematu. Warianty jednego zadania liczą się raz. */
  total: number
  /** Suma punktów za wszystkie zadania tematu, czyli jego waga na egzaminie. */
  points?: number
  /** Zadania, które uczeń zrobił co najmniej raz. */
  done: number
  /** Zrobione zadania, które czekają na powtórkę. */
  due: number
  /**
   * Ostatnio rozwiązane warianty zadań tematu (najwyżej 20) i ile z nich było dobrze. Wariant
   * to zadanie z innymi liczbami, z arkusza CKE albo wygenerowane. Starsze warianty wypadają,
   * więc słaby początek nie zaniża wyniku, gdy uczeń się poprawi.
   */
  recent: { attempts: number; correct: number }
  lastActivity?: Date
}

export interface MapProgress<Id extends string> {
  /** Temat bez wpisu jest jeszcze nieruszony. */
  topics: Partial<Record<Id, TopicProgress>>
  /** Ostatnio robiony temat, zaznaczony na mapie kółkiem. */
  lastStation?: Id
}
