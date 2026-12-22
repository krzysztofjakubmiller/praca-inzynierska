<script setup lang="ts">
import { computed, ref, useTemplateRef } from 'vue'
import AiSolution from '@/components/task/AiSolution.vue'
import AiTutor from '@/components/task/AiTutor.vue'
import MathText from '@/components/task/MathText.vue'
import type { Photo } from '@/photo'
import { Rejected, type Graded, type PracticeTask } from '@/practice'
import { canCheck, keyText, type CheckedTask, type SheetGiven } from '@/sheets'

// Sprawdzenie jednego zadania w trakcie arkusza i rozmowa z Konduktorem, jak w ćwiczeniach.
// Ocena trudności zostaje na ekranie wyniku, po oddaniu arkusza.
const props = defineProps<{
  task: PracticeTask
  given: SheetGiven
  // Zdjęcie rozwiązania zamiast wpisanego wyniku.
  photo: Photo | null
  about: string
  check: () => Promise<void>
  busy: boolean
}>()

const checked = defineModel<CheckedTask>('checked')

const problem = ref('')
const tutor = useTemplateRef<InstanceType<typeof AiTutor>>('tutor')

const isOpen = computed(() => props.task.answer_format === 'otwarte')
const isProof = computed(() => isOpen.value && !props.task.results?.length)
const correct = computed(() => checked.value?.points === checked.value?.max_points)
const key = computed(() =>
  keyText({ answer_format: props.task.answer_format, key: checked.value?.answer ?? '' }),
)
const grading = computed(() =>
  isOpen.value && checked.value && !checked.value.photo && !correct.value
    ? { solutionId: checked.value.id, mode: 'arkusz' as const, answers: props.given.answers }
    : null,
)

async function send() {
  problem.value = ''
  try {
    await props.check()
  } catch (error) {
    problem.value =
      error instanceof Rejected
        ? error.problems.join(' ')
        : 'Nie udało się połączyć z serwerem. Spróbuj jeszcze raz.'
  }
}

function onGraded(graded: Graded) {
  checked.value = graded
}
</script>

<template>
  <div class="sheet-check">
    <template v-if="!checked">
      <div class="sheet-check__actions">
        <button
          type="button"
          class="button"
          :disabled="busy || (!photo && !canCheck(task, given))"
          @click="send"
        >
          {{ busy ? 'Sprawdzam' : isOpen ? 'Wyślij odpowiedź' : 'Sprawdź odpowiedź' }}
        </button>
        <button type="button" class="button button--quiet" @click="tutor?.open()">
          Zapytaj Konduktora
        </button>
      </div>
      <p class="sheet-check__hint">
        Po sprawdzeniu odpowiedzi nie da się już zmienić.
        <template v-if="!photo && (task.results?.length ?? 0) > 1">Puste pole to brak wyniku.</template>
      </p>
    </template>

    <template v-else>
      <p
        v-if="!isProof || checked.explanation"
        class="sheet-check__result"
        :class="correct ? 'sheet-check__result--right' : 'sheet-check__result--wrong'"
        role="status"
      >
        <template v-if="correct">Dobrze</template>
        <template v-else-if="isOpen">
          {{ checked.points }} z {{ checked.max_points }} pkt<template v-if="!isProof"
            >. Poprawny wynik: <MathText :text="key"
          /></template>
        </template>
        <template v-else>Źle. Poprawna odpowiedź: {{ key }}</template>
      </p>
      <p v-if="checked.explanation" class="scroll-wide">Konduktor: <MathText :text="checked.explanation" /></p>
      <details v-if="checked.reading" class="sheet-check__hint scroll-wide">
        <summary>Tak AI odczytało twoje rozwiązanie</summary>
        <MathText :text="checked.reading" />
      </details>
      <p v-if="grading" class="sheet-check__hint">
        Wyślij konduktorowi zdjęcie rozwiązania z kartki, a dostaniesz punkty za to, co jest dobrze.
      </p>
      <div class="sheet-check__actions">
        <button type="button" class="button button--quiet" @click="tutor?.open()">
          {{ grading ? 'Wyślij rozwiązanie konduktorowi' : 'Zapytaj Konduktora' }}
        </button>
      </div>
      <AiSolution :task-id="task.id" :variant="task.variant" />
    </template>

    <p v-if="problem" class="sheet-check__problem" role="alert">{{ problem }}</p>

    <AiTutor
      ref="tutor"
      :task-id="task.id"
      :variant="task.variant"
      :checked="checked !== undefined"
      :about="about"
      :grading="grading"
      :card="task.exam !== 'e8'"
      notes
      @graded="onGraded"
    />
  </div>
</template>

<style scoped>
.sheet-check {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1rem;
}

.sheet-check__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.sheet-check__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.sheet-check__hint summary {
  cursor: pointer;
}

.sheet-check__result {
  font-size: clamp(1.25rem, 1.1rem + 0.6vw, 1.5rem);
  font-weight: 750;
  line-height: 1.3;
}

.sheet-check__result--right {
  color: var(--correct);
}

.sheet-check__result--wrong,
.sheet-check__problem {
  color: var(--danger);
}

.sheet-check__problem {
  font-weight: 600;
}
</style>
