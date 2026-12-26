import type { Line, MapGraph, Station } from '../types'

// Trudności są na razie przykładowe.
const stations = {
  logarytmy: {
    name: 'Logarytmy',
    difficulty: 1,
    description:
      'Logarytm odpowiada na pytanie, do jakiej potęgi podnieść podstawę, żeby dostać daną liczbę. Liczysz logarytmy i upraszczasz wyrażenia, w których występują.',
  },
  potegi: {
    name: 'Potęgi',
    difficulty: 0,
    description:
      'Działania na potęgach i pierwiastkach, zapis bardzo dużych i bardzo małych liczb oraz przybliżenia.',
  },
  algebra: {
    name: 'Algebra',
    difficulty: 0,
    description:
      'Przekształcanie wyrażeń: wzory skróconego mnożenia, wyłączanie wspólnego czynnika przed nawias i upraszczanie. Przyda ci się przy równaniach i funkcjach.',
  },
  'dowody-algebra': {
    name: 'Dowody algebra',
    difficulty: 3,
    description:
      'Zadania typu „wykaż, że”: udowadniasz nierówność albo podzielność liczb. Liczy się każdy krok rozumowania.',
  },
  'rownania-nierownosci': {
    name: 'Równania. Nierówności',
    shortName: 'Równania i nierówności',
    difficulty: 1,
    description:
      'Równania i nierówności liniowe oraz proste równania wymierne. Sprawdzasz, które liczby spełniają warunek, i zapisujesz zbiór rozwiązań.',
  },
  wykresy: {
    name: 'Wykresy',
    difficulty: 0,
    description:
      'Odczytujesz z wykresu dziedzinę, zbiór wartości, miejsca zerowe i to, gdzie funkcja rośnie, a gdzie maleje. Poznasz też przesuwanie wykresów.',
  },
  wielomiany: {
    name: 'Wielomiany',
    difficulty: 1,
    description:
      'Dodawanie i mnożenie wielomianów, rozkład na czynniki i rozwiązywanie równań wielomianowych, na przykład trzeciego stopnia.',
  },
  'wartosc-bezwzgledna': {
    name: 'Wartość bezwzględna',
    difficulty: 1,
    description:
      'Wartość bezwzględna to odległość liczby od zera na osi liczbowej. Rozwiązujesz proste równania i nierówności, w których występuje.',
  },
  'funkcja-liniowa': {
    name: 'Funkcja liniowa',
    difficulty: 0,
    description:
      'Funkcja, której wykres jest prostą. Rysujesz ją, odczytujesz współczynniki i wyznaczasz wzór prostej przez dwa punkty.',
  },
  'uklad-rownan': {
    name: 'Układ równań',
    difficulty: 1,
    description:
      'Dwa równania z dwiema niewiadomymi, rozwiązywane podstawianiem albo przeciwnymi współczynnikami. Rozwiązanie to punkt przecięcia dwóch prostych.',
  },
  ciagi: {
    name: 'Ciągi',
    difficulty: 1,
    description:
      'Ciągi arytmetyczne i geometryczne: kolejne wyrazy, wzór ogólny i suma wyrazów. Przydają się w zadaniach o oszczędzaniu i wzroście.',
  },
  'funkcja-kwadratowa': {
    name: 'Funkcja kwadratowa',
    narrowName: 'Funkcja kwadrat.',
    difficulty: 2,
    description:
      'Parabola, delta, miejsca zerowe i wierzchołek. Przechodzisz między postaciami wzoru i rozwiązujesz nierówności kwadratowe.',
  },
  optymalizacja: {
    name: 'Optymalizacja',
    difficulty: 3,
    description:
      'Szukasz największej albo najmniejszej wartości, na przykład największego pola przy danym obwodzie. Zwykle sprowadza się to do wierzchołka paraboli.',
  },
  'inne-funkcje': {
    name: 'Inne funkcje',
    difficulty: 2,
    description:
      'Funkcja wykładnicza i proporcjonalność odwrotna: ich wykresy, własności i zastosowania, na przykład w zadaniach o wzroście i zaniku.',
  },
  procenty: {
    name: 'Procenty',
    difficulty: 0,
    description:
      'Obliczenia procentowe w praktyce: podwyżki, obniżki, lokaty i różnica między procentem a punktem procentowym.',
  },
  statystyka: {
    name: 'Statystyka',
    difficulty: 0,
    description:
      'Średnia, mediana, dominanta i odchylenie standardowe. Liczysz je z danych i odczytujesz informacje z tabel i diagramów.',
  },
  kombinatoryka: {
    name: 'Kombinatoryka',
    difficulty: 1,
    description:
      'Liczenie możliwości: ile jest kodów, ustawień albo wyborów. Poznasz regułę mnożenia i regułę dodawania.',
  },
  'rachunek-prawdopodobienstwa': {
    name: 'Rachunek prawdopodobieństwa',
    shortName: 'Prawdopodobieństwo',
    narrowName: 'Prawdop.',
    difficulty: 2,
    description:
      'Obliczasz szansę zdarzenia jako stosunek wyników sprzyjających do wszystkich możliwych. Przydają się tu kombinatoryka i zdarzenie przeciwne.',
  },
  'geometria-analityczna': {
    name: 'Geometria analityczna',
    difficulty: 1,
    description:
      'Punkty i proste w układzie współrzędnych: odległość, środek odcinka, proste równoległe i prostopadłe. Zamiast mierzyć na rysunku, liczysz ze współrzędnych.',
  },
  trygonometria: {
    name: 'Trygonometria',
    difficulty: 2,
    description:
      'Sinus, cosinus i tangens w trójkącie prostokątnym oraz związki między nimi. Pozwalają liczyć boki i kąty bez mierzenia.',
  },
  planimetria: {
    name: 'Planimetria',
    difficulty: 1,
    description:
      'Trójkąty, czworokąty i okręgi: pola, obwody, twierdzenia Pitagorasa i Talesa oraz podobieństwo figur.',
  },
  stereometria: {
    name: 'Stereometria',
    difficulty: 2,
    description:
      'Graniastosłupy, ostrosłupy, walec, stożek i kula. Liczysz objętości, pola powierzchni i kąty w bryłach.',
  },
} satisfies Record<string, Station>

export type BasicStationId = keyof typeof stations

const lines: Line<BasicStationId>[] = [
  {
    id: 'liczbowa',
    name: 'Liczbowa',
    color: 1,
    stations: ['logarytmy', 'potegi', 'algebra', 'dowody-algebra'],
  },
  {
    id: 'funkcyjna',
    name: 'Funkcyjna',
    color: 2,
    stations: [
      'algebra',
      'rownania-nierownosci',
      'wykresy',
      'wielomiany',
      'wartosc-bezwzgledna',
      'funkcja-liniowa',
      'uklad-rownan',
      'ciagi',
      'funkcja-kwadratowa',
      'optymalizacja',
      'inne-funkcje',
    ],
  },
  {
    id: 'statystyczna',
    name: 'Statystyczna',
    color: 3,
    stations: ['procenty', 'statystyka', 'potegi', 'kombinatoryka', 'rachunek-prawdopodobienstwa'],
  },
  {
    id: 'geometryczna',
    name: 'Geometryczna',
    color: 4,
    stations: [
      'funkcja-liniowa',
      'geometria-analityczna',
      'trygonometria',
      'planimetria',
      'stereometria',
    ],
  },
]

const studyOrder: readonly BasicStationId[] = [
  'procenty',
  'potegi',
  'logarytmy',
  'algebra',
  'wykresy',
  'statystyka',
  'inne-funkcje',
  'wartosc-bezwzgledna',
  'funkcja-liniowa',
  'uklad-rownan',
  'rownania-nierownosci',
  'funkcja-kwadratowa',
  'wielomiany',
  'optymalizacja',
  'ciagi',
  'trygonometria',
  'planimetria',
  'geometria-analityczna',
  'kombinatoryka',
  'rachunek-prawdopodobienstwa',
  'dowody-algebra',
  'stereometria',
]

// Najmniej nauki na 40%, gdy punkty z matury majowej liczą się podwójnie. W każdym pełnym arkuszu
// od grudnia 2024 do grudnia 2026 te tematy dały co najmniej 26 z 50 punktów.
const easyOrder: readonly BasicStationId[] = [
  'statystyka',
  'algebra',
  'rownania-nierownosci',
  'wykresy',
  'funkcja-liniowa',
  'ciagi',
  'geometria-analityczna',
  'trygonometria',
  'planimetria',
]

export const BASIC_GRAPH: MapGraph<BasicStationId> = {
  stations,
  lines,
  start: 'logarytmy',
  studyOrder,
  easyOrder,
}
