import { ref, type InjectionKey } from 'vue'

export function solutionState() {
  return {
    text: ref(''),
    requestId: ref<number | null>(null),
    busy: ref(false),
    problem: ref<{ text: string; retry: boolean } | null>(null),
  }
}

export const sheetSolutions: InjectionKey<Map<number, ReturnType<typeof solutionState>>> =
  Symbol('sheetSolutions')
