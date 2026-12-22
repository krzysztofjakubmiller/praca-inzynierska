import { ref } from 'vue'

// Nowe strony, przy których w menu świeci kropka, dopóki uczeń na nie nie wejdzie. Klucz to
// nazwa trasy; po kilku tygodniach wpis można usunąć.
const NEW_PAGES = ['diagnostic']

const KEY = 'widziane-nowosci'

function loadSeen(): string[] {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '[]')
  } catch {
    return []
  }
}

const seen = ref(loadSeen())

export const isNew = (page: string) => NEW_PAGES.includes(page) && !seen.value.includes(page)

export function markSeen(page: string) {
  if (!isNew(page)) return
  seen.value = [...seen.value, page]
  try {
    localStorage.setItem(KEY, JSON.stringify(seen.value))
  } catch {
    // Bez zapisu kropka wróci po odświeżeniu.
  }
}
