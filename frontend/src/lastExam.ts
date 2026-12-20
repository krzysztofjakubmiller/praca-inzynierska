import { computed, ref } from 'vue'
import { EXAMS, type Exam } from '@/config/exams'
import { profile, profileExamId } from '@/profile'

// Egzamin, którego mapę uczeń ostatnio otworzył. Pamięta go przeglądarka, żeby konto po
// odświeżeniu strony nie wracało do innego egzaminu.
const KEY = 'ostatni-egzamin'

function saved(): Exam['id'] | null {
  const id = localStorage.getItem(KEY)
  return EXAMS.find((exam) => exam.id === id)?.id ?? null
}

export const lastExam = ref(saved())

export function rememberExam(id: Exam['id']) {
  lastExam.value = id
  localStorage.setItem(KEY, id)
}

/**
 * Egzamin, w którego kolorach jest konto i do którego wraca jego strzałka: ostatnio otwarty,
 * o ile uczeń dalej ma na niego bilet.
 */
export const accountExamId = computed(() => {
  const last = lastExam.value
  if (last && (!profile.value || profile.value.exams.includes(last))) return last
  return profileExamId.value
})
