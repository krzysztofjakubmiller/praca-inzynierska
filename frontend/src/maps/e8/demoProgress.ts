import { daysAgo } from '@/utils/daysAgo'
import type { DiagnosticSheets } from '../nextStep'
import type { MapProgress } from '../types'
import type { E8StationId } from './graph'

// Postęp wymyślonego ucznia, dopóki nie ma serwera. Jak na maturach: pusty, częściowy i pełny
// kontur i od 0 do 4 pasażerów.
export const E8_DEMO_PROGRESS: MapProgress<E8StationId> = {
  lastStation: 'rownania-i-zadania-tekstowe',
  topics: {
    ulamki: {
      total: 24,
      done: 24,
      due: 2,
      recent: { attempts: 20, correct: 18 },
      lastActivity: daysAgo(5),
    },
    'cyfry-podzielnosc': {
      total: 18,
      done: 18,
      due: 0,
      recent: { attempts: 18, correct: 17 },
      lastActivity: daysAgo(12),
    },
    'rownania-i-zadania-tekstowe': {
      total: 22,
      done: 10,
      due: 6,
      recent: { attempts: 10, correct: 4 },
      lastActivity: daysAgo(0),
    },
    'procenty-i-ceny': {
      total: 20,
      done: 8,
      due: 1,
      recent: { attempts: 8, correct: 7 },
      lastActivity: daysAgo(1),
    },
    potegi: {
      total: 16,
      done: 5,
      due: 3,
      recent: { attempts: 5, correct: 3 },
      lastActivity: daysAgo(7),
    },
    'katy-i-symetria': {
      total: 20,
      done: 12,
      due: 9,
      recent: { attempts: 12, correct: 7 },
      lastActivity: daysAgo(3),
    },
    'dane-i-srednia': {
      total: 14,
      done: 3,
      due: 0,
      recent: { attempts: 3, correct: 3 },
      lastActivity: daysAgo(15),
    },
  },
}

export const E8_DEMO_SHEETS: DiagnosticSheets = { last: daysAgo(12), next: daysAgo(-16) }
