<script setup lang="ts">
import { inject, onMounted } from 'vue'
import { sheetSolutions, solutionState } from './solutionState'
import AiFeedback from '@/components/task/AiFeedback.vue'
import MathText from '@/components/task/MathText.vue'
import { aiProblem, showAiSolution, type TaskVariant } from '@/practice'

// Pełne rozwiązanie od AI na prośbę ucznia, dostępne dopiero po sprawdzeniu odpowiedzi.
// Tekst dopisuje się kawałkami; reakcje ucznia pojawiają się dopiero przy całym rozwiązaniu.
const props = defineProps<{ taskId: number; variant?: TaskVariant | null; autostart?: boolean }>()

const solutions = inject(sheetSolutions, null)
const state = solutions?.get(props.taskId) ?? solutionState()
solutions?.set(props.taskId, state)
const { text, requestId, busy, problem } = state

async function show() {
  busy.value = true
  problem.value = null
  text.value = ''
  try {
    requestId.value = await showAiSolution(
      props.taskId,
      (piece) => {
        text.value += piece
      },
      props.variant,
    )
  } catch (error) {
    text.value = ''
    problem.value = aiProblem(error, 'Połączenie się urwało, zanim rozwiązanie było gotowe.')
  } finally {
    busy.value = false
  }
}

// Uczeń poprosił o rozwiązanie bez odpowiadania, więc nie musi klikać drugi raz.
onMounted(() => {
  if (props.autostart && !text.value && !busy.value) show()
})
</script>

<template>
  <section v-if="text || busy" class="ai-solution">
    <h3 class="ai-solution__title">Rozwiązanie krok po kroku</h3>
    <MathText v-if="text" :text="text" />
    <p v-else class="ai-solution__wait" role="status">Chwila…</p>
    <AiFeedback v-if="requestId" :request-id="requestId" about="pomoc" />
  </section>
  <div v-else class="ai-solution">
    <button
      v-if="!problem || problem.retry"
      type="button"
      class="button button--quiet ai-solution__show"
      @click="show"
    >
      {{ problem ? 'Spróbuj ponownie' : 'Pokaż rozwiązanie krok po kroku' }}
    </button>
    <p v-if="problem" class="ai-solution__problem" role="alert">{{ problem.text }}</p>
  </div>
</template>

<style scoped>
.ai-solution {
  display: grid;
  gap: 0.5rem;
  line-height: 1.55;
}

.ai-solution__title {
  font-size: 1.0625rem;
  font-weight: 700;
}

/* Długi napis na wąskim telefonie zawija się, zamiast wychodzić poza kartę. */
.ai-solution__show {
  justify-self: start;
  max-width: 100%;
  white-space: normal;
  text-wrap: balance;
}

.ai-solution__wait {
  color: var(--ink-soft);
}

.ai-solution__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
