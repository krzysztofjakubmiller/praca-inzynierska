import type { LocationQuery, RouteLocationRaw } from 'vue-router'
import { loadAccount } from '@/account'
import { EXAMS, type Exam } from '@/config/exams'

// Bilet wybiera się na wizytówce. Egzamin jedzie w adresie przez logowanie aż do strony biletów.
export function purchasedExam(query: LocationQuery): Exam | undefined {
  return EXAMS.find((item) => item.id === query.egzamin)
}

/** Zalogowany trafia od razu do biletów, a niezalogowany najpierw na logowanie. */
export async function purchaseRoute(exam: Exam['id']): Promise<RouteLocationRaw> {
  const account = await loadAccount().catch(() => null)
  return { name: account ? 'payment' : 'login', query: { egzamin: exam } }
}
