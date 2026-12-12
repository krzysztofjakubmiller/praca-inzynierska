import type { RouteLocationRaw, Router } from 'vue-router'

// Strzałka w lewym górnym rogu działa jak gest cofania, gdy poprzednia strona w historii to ta,
// do której prowadzi. Inaczej podmienia bieżący adres, żeby historia nie rosła o pętle
// zadanie, lista, zadanie, a cofanie z celu prowadziło tam, gdzie cofałoby z bieżącej strony.
export function backTo(router: Router, target: RouteLocationRaw): void {
  if (window.history.state?.back === router.resolve(target).fullPath) router.back()
  else router.replace(target)
}
