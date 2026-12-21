import type { Line, MapGraph, Station } from '../types'

// Trudności są na razie przykładowe.
const stations = {
  'cyfry-podzielnosc': {
    name: 'Cyfry i podzielność',
    difficulty: 0,
    description:
      'Zapis liczb i ich cyfry, cechy podzielności, NWD i NWW, zaokrąglanie oraz liczby rzymskie.',
  },
  ulamki: {
    name: 'Ułamki',
    difficulty: 0,
    description:
      'Dodajesz, odejmujesz, mnożysz i dzielisz ułamki zwykłe i dziesiętne. Pilnujesz kolejności działań.',
  },
  potegi: {
    name: 'Potęgi',
    difficulty: 1,
    description:
      'Potęgi i działania na nich. Bardzo duże i bardzo małe liczby zapisujesz w notacji wykładniczej.',
  },
  pierwiastki: {
    name: 'Pierwiastki',
    difficulty: 1,
    description:
      'Pierwiastki kwadratowe i sześcienne. Szacujesz, między jakimi liczbami leży pierwiastek, i wyłączasz czynnik przed znak pierwiastka.',
  },
  'os-i-uklad-wspolrzednych': {
    name: 'Oś i układ współrzędnych',
    difficulty: 0,
    description:
      'Zaznaczasz liczby na osi i liczysz odległość między nimi. W układzie współrzędnych odczytujesz punkty i odcinki.',
  },
  'wyrazenia-i-wzory': {
    name: 'Wyrażenia i wzory',
    difficulty: 1,
    description:
      'Zapisujesz i upraszczasz wyrażenia, także odczytane z rysunku. Liczysz wartość ze wzoru i przekształcasz wzór, żeby wyznaczyć inną wielkość.',
  },
  'rownania-i-zadania-tekstowe': {
    name: 'Równania i zadania tekstowe',
    difficulty: 2,
    description:
      'Rozwiązujesz równania z jedną niewiadomą. Najtrudniej jest ułożyć równanie do treści zadania.',
  },
  'procenty-i-ceny': {
    name: 'Procenty i ceny',
    difficulty: 1,
    description:
      'Liczysz procent liczby, podwyżki, obniżki i rabaty. Sprawdzasz, ile kosztuje towar po kilku zmianach ceny.',
  },
  proporcje: {
    name: 'Proporcje',
    difficulty: 1,
    description:
      'Dzielisz liczbę w danym stosunku, rozpoznajesz wielkości wprost proporcjonalne i liczysz wymiary w skali.',
  },
  'dane-i-srednia': {
    name: 'Dane i średnia',
    difficulty: 0,
    description:
      'Odczytujesz dane z tabel, diagramów i wykresów oraz liczysz średnią arytmetyczną.',
  },
  'liczenie-i-prawdopodobienstwo': {
    name: 'Liczenie i prawdopodobieństwo',
    difficulty: 2,
    description:
      'Liczysz, ile jest obiektów albo możliwych sytuacji, i odkrywasz reguły w ciągach liczb. Do tego proste prawdopodobieństwo.',
  },
  'katy-i-symetria': {
    name: 'Kąty i trójkąty',
    difficulty: 1,
    description:
      'Kąty w trójkątach i czworokątach oraz przy prostych równoległych. Do tego trójkąty przystające i osie symetrii.',
  },
  'dlugosci-i-obwody': {
    name: 'Długości i obwody',
    difficulty: 2,
    description:
      'Twierdzenie Pitagorasa, obwody wielokątów i długość okręgu. Często trzeba najpierw znaleźć brakujący bok.',
  },
  pola: {
    name: 'Pola',
    difficulty: 1,
    description: 'Pola trójkątów, czworokątów i koła, także figur złożonych z kilku części.',
  },
  bryly: {
    name: 'Bryły',
    difficulty: 3,
    description:
      'Sześcian, prostopadłościan, graniastosłupy i ostrosłupy. Rysujesz siatki i liczysz objętość oraz pole powierzchni.',
  },
  'czas-predkosc-skala': {
    name: 'Czas i prędkość',
    difficulty: 1,
    description: 'Zegar i kalendarz, droga, prędkość i czas oraz zamiana jednostek.',
  },
} satisfies Record<string, Station>

export type E8StationId = keyof typeof stations

const lines: Line<E8StationId>[] = [
  {
    id: 'liczbowa',
    name: 'Liczbowa',
    color: 1,
    stations: ['cyfry-podzielnosc', 'ulamki', 'potegi', 'pierwiastki', 'os-i-uklad-wspolrzednych'],
  },
  {
    id: 'algebraiczna',
    name: 'Algebraiczna',
    color: 2,
    stations: [
      'wyrazenia-i-wzory',
      'rownania-i-zadania-tekstowe',
      'ulamki',
      'procenty-i-ceny',
      'proporcje',
    ],
  },
  {
    id: 'geometryczna',
    name: 'Geometryczna',
    color: 4,
    stations: ['katy-i-symetria', 'dlugosci-i-obwody', 'pierwiastki', 'pola', 'bryly'],
  },
  {
    id: 'na-co-dzien',
    name: 'Na co dzień',
    color: 3,
    stations: [
      'dane-i-srednia',
      'liczenie-i-prawdopodobienstwo',
      'procenty-i-ceny',
      'czas-predkosc-skala',
    ],
  },
]

export const E8_GRAPH: MapGraph<E8StationId> = { stations, lines, start: 'ulamki' }
