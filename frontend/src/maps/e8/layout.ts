import type { MapLayout } from '../types'
import type { E8StationId } from './graph'

// W pionie Liczbowa i Algebraiczna biegną jedną osią przez środek. Obrócona do poziomu taka
// mapa robi się płaska, więc na szerokim ekranie stacje stoją w zygzaku.
export const E8_LAYOUT: MapLayout<E8StationId> = {
  points: {
    'katy-i-symetria': { x: 0, y: 0 },
    'dlugosci-i-obwody': { x: 0, y: 1 },
    'os-i-uklad-wspolrzednych': { x: 1, y: 1 },
    pierwiastki: { x: 1, y: 2 },
    pola: { x: 2, y: 3 },
    'wyrazenia-i-wzory': { x: 0, y: 4 },
    bryly: { x: 2, y: 4 },
    'rownania-i-zadania-tekstowe': { x: 0, y: 5 },
    potegi: { x: 1, y: 5 },
    ulamki: { x: 1, y: 6 },
    'cyfry-podzielnosc': { x: 0, y: 7 },
    'czas-predkosc-skala': { x: 2, y: 7 },
    'procenty-i-ceny': { x: 1, y: 8 },
    'liczenie-i-prawdopodobienstwo': { x: 0, y: 9 },
    proporcje: { x: 1, y: 9 },
    'dane-i-srednia': { x: 0, y: 10 },
  },
  landscapePoints: {
    'katy-i-symetria': { x: 0, y: 0 },
    'os-i-uklad-wspolrzednych': { x: 2, y: 0 },
    'wyrazenia-i-wzory': { x: 0, y: 1 },
    'dlugosci-i-obwody': { x: 1, y: 1 },
    'rownania-i-zadania-tekstowe': { x: 0, y: 2 },
    pierwiastki: { x: 2, y: 2 },
    potegi: { x: 1, y: 3 },
    pola: { x: 2, y: 3 },
    ulamki: { x: 0, y: 4 },
    bryly: { x: 2, y: 4 },
    'cyfry-podzielnosc': { x: 0, y: 5 },
    'czas-predkosc-skala': { x: 2, y: 5 },
    'procenty-i-ceny': { x: 2, y: 6 },
    'liczenie-i-prawdopodobienstwo': { x: 1, y: 7 },
    proporcje: { x: 2, y: 7 },
    'dane-i-srednia': { x: 0, y: 8 },
  },
  labels: {
    pierwiastki: { portrait: 'right' },
    'procenty-i-ceny': { portrait: 'right' },
    'liczenie-i-prawdopodobienstwo': { portrait: 'left' },
  },
}
