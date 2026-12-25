import type { Line, MapGraph, Station } from '../types'

// Trudności są ustalone po przejrzeniu wszystkich zadań stacji.
const stations = {
  liczenie: {
    name: 'Liczenie',
    difficulty: 1,
    description:
      'Zliczasz liczby i sytuacje, które spełniają podane warunki. Do tego suma cyfr i zaokrąglanie.',
  },
  podzielnosc: {
    name: 'Podzielność',
    difficulty: 1,
    description: 'Cechy podzielności, wspólne dzielniki i wielokrotności oraz dzielenie z resztą.',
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
  'os-liczbowa': {
    name: 'Oś liczbowa',
    difficulty: 0,
    description:
      'Odczytujesz i zaznaczasz liczby na osi, także ujemne. Liczysz odległość między nimi.',
  },
  'uklad-wspolrzednych': {
    name: 'Układ współrzędnych',
    difficulty: 0,
    description:
      'Odczytujesz współrzędne punktów, znajdujesz środek odcinka i rozpoznajesz figury.',
  },
  wyrazenia: {
    name: 'Wyrażenia',
    difficulty: 1,
    description:
      'Zapisujesz i upraszczasz wyrażenia, także odczytane z rysunku, i liczysz ich wartość.',
  },
  wzory: {
    name: 'Wzory',
    difficulty: 1,
    description: 'Liczysz wartość ze wzoru i przekształcasz wzór, żeby wyznaczyć inną wielkość.',
  },
  'rownania-i-zadania-tekstowe': {
    name: 'Równania i zadania tekstowe',
    narrowName: 'Równania i zad. tekstowe',
    difficulty: 2,
    description:
      'Rozwiązujesz równania z jedną niewiadomą. Najtrudniej jest ułożyć równanie do treści zadania.',
  },
  'procenty-i-ceny': {
    name: 'Procenty',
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
  'diagramy-i-tabele': {
    name: 'Diagramy i tabele',
    difficulty: 0,
    description: 'Odczytujesz i porównujesz dane z tabel oraz diagramów słupkowych i kołowych.',
  },
  srednia: {
    name: 'Średnia',
    difficulty: 0,
    description:
      'Liczysz średnią arytmetyczną i szukasz brakującej liczby, gdy średnia jest podana.',
  },
  prawdopodobienstwo: {
    name: 'Prawdopodobieństwo',
    narrowName: 'Prawdop.',
    difficulty: 1,
    description:
      'Losujesz kule, losy i liczby. Liczysz, jaka część wszystkich wyników pasuje do zdarzenia.',
  },
  'katy-i-symetria': {
    name: 'Kąty',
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
    difficulty: 2,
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
    stations: ['liczenie', 'podzielnosc', 'ulamki', 'potegi', 'pierwiastki', 'os-liczbowa'],
  },
  {
    id: 'algebraiczna',
    name: 'Algebraiczna',
    color: 2,
    stations: ['wzory', 'wyrazenia', 'rownania-i-zadania-tekstowe', 'ulamki'],
  },
  {
    id: 'geometryczna',
    name: 'Geometryczna',
    color: 4,
    stations: [
      'uklad-wspolrzednych',
      'katy-i-symetria',
      'dlugosci-i-obwody',
      'pierwiastki',
      'pola',
      'bryly',
    ],
  },
  {
    id: 'na-co-dzien',
    name: 'Na co dzień',
    color: 3,
    stations: ['ulamki', 'procenty-i-ceny', 'proporcje', 'czas-predkosc-skala'],
  },
  {
    id: 'dane-i-szansa',
    name: 'Dane i szansa',
    color: 5,
    stations: ['prawdopodobienstwo', 'procenty-i-ceny', 'srednia', 'diagramy-i-tabele'],
  },
]

const studyOrder: readonly E8StationId[] = [
  'ulamki',
  'os-liczbowa',
  'podzielnosc',
  'procenty-i-ceny',
  'czas-predkosc-skala',
  'proporcje',
  'wyrazenia',
  'rownania-i-zadania-tekstowe',
  'potegi',
  'pierwiastki',
  'katy-i-symetria',
  'dlugosci-i-obwody',
  'pola',
  'uklad-wspolrzednych',
  'diagramy-i-tabele',
  'srednia',
  'bryly',
  'wzory',
  'prawdopodobienstwo',
  'liczenie',
]

export const E8_GRAPH: MapGraph<E8StationId> = {
  stations,
  lines,
  start: 'ulamki',
  studyOrder,
}
