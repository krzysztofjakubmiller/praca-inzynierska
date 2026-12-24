<script setup lang="ts">
import { computed } from 'vue'
import TaskFigure from '@/components/figures/TaskFigure.vue'
import AnswerInput from '@/components/task/AnswerInput.vue'
import MatchingTable from '@/components/task/MatchingTable.vue'
import PhotoAnswer from '@/components/task/PhotoAnswer.vue'
import MathText from '@/components/task/MathText.vue'
import TrueFalseTable from '@/components/task/TrueFalseTable.vue'
import TaskWhiteboard from '@/components/task/TaskWhiteboard.vue'
import { coordinatePlaneSpan, numberLineRange } from '@/figures'
import {
  isShortContent,
  splitInstructions,
  withChoice,
  withMatching,
  withTrueFalse,
  type PracticeTask,
} from '@/practice'
import type { Photo } from '@/photo'
import { checkedResult, type SheetGiven } from '@/sheets'

// Treść i odpowiedź zadania w arkuszu. Odpowiedź można zmieniać do sprawdzenia zadania albo do
// oddania arkusza. checking: zadanie można sprawdzić od razu, więc zadanie otwarte przyjmuje też
// zdjęcie rozwiązania. W teście diagnostycznym nie ma sprawdzania w trakcie.
// boardKey: pod tym kluczem tablica zadania zostaje w karcie przeglądarki do końca arkusza.
const props = defineProps<{
  task: PracticeTask
  checking: boolean
  busy: boolean
  boardKey: string
}>()

const emit = defineEmits<{ write: [] }>()

const photo = defineModel<Photo | null>('photo', { required: true })
const given = defineModel<SheetGiven>('given', { required: true })

const choices = computed(() =>
  Object.entries(props.task.choices ?? {}).map(([label, text]) => ({ label, text })),
)
const contentParts = computed(() => splitInstructions(props.task.content))
const short = computed(() => isShortContent(props.task.content) && !props.task.figures?.content)
const figures = computed(() => Object.values(props.task.figures ?? {}))
const range = computed(() => numberLineRange(figures.value))
const span = computed(() => coordinatePlaneSpan(figures.value))
const format = computed(() => props.task.answer_format)
const results = computed(() => props.task.results ?? [])
// Tabele P/F i dwa wybory czytają znak z każdego miejsca, a spacja to brak wyboru.
const marks = computed(() => given.value.answer.padEnd(choices.value.length, ' '))

function setAnswer(answer: string) {
  given.value = { ...given.value, answer }
}

function setField(index: number, field: 'answers' | 'readable', value: string | boolean | null) {
  const values = [...given.value[field]]
  values[index] = value
  given.value = { ...given.value, [field]: values }
}

// Po sprawdzeniu dobra odpowiedź jest zielona, a zła zaznaczona przez ucznia czerwona.
function markOf(label: string): 'correct' | 'wrong' | null {
  const key = given.value.checked?.answer
  if (key === undefined) return null
  if (key.includes(label)) return 'correct'
  return given.value.answer.includes(label) ? 'wrong' : null
}

// Przy kilku wynikach i niepełnych punktach nie wiadomo, który jest zły, więc pola zostają neutralne.
const resultCorrect = computed(() => {
  const result = checkedResult(props.task, given.value)
  if (result === 'right') return true
  return result === 'wrong' && results.value.length === 1 ? false : null
})

function label(index: number): string {
  const result = results.value[index]!
  if (result.part) return `Część ${result.part} (${result.points} pkt)`
  return result.label ?? 'Wynik'
}
</script>

<template>
  <article class="sheet-task" :style="{ '--figure-color': `var(--exam-${task.exam})` }">
    <div class="sheet-task__content" :class="{ 'sheet-task__content--short': short }">
      <MathText
        v-for="(part, index) in contentParts"
        :key="index"
        :text="part.text"
        :class="{ 'sheet-task__instruction': part.instruction }"
      />
    </div>
    <TaskFigure
      v-if="task.figures?.content"
      :figure="task.figures.content"
      :range="range"
      :span="span"
    />
    <!-- Brudnopis jak w ćwiczeniach, ale bez Konduktora, bo na egzaminie nikt nie pomaga. -->
    <TaskWhiteboard :storage-key="boardKey">
      <template #task>
        <MathText :text="task.content" />
      </template>
      <template v-if="task.figures?.content" #figure>
        <TaskFigure :figure="task.figures.content" :range="range" :span="span" quiet />
      </template>
    </TaskWhiteboard>

    <div
      v-if="format === 'wielokrotny-wybor' || format === 'dwa-wybory'"
      class="sheet-task__choices"
      :class="{ 'sheet-task__choices--pairs': format === 'dwa-wybory' }"
    >
      <button
        v-for="choice in choices"
        :key="choice.label"
        type="button"
        class="sheet-task__choice"
        :class="markOf(choice.label) && `sheet-task__choice--${markOf(choice.label)}`"
        :aria-pressed="given.answer.includes(choice.label)"
        :disabled="given.checked !== undefined"
        @click="setAnswer(withChoice(given.answer, format, choice.label))"
      >
        <strong>{{ choice.label }}.</strong>
        <span class="sheet-task__choice-body">
          <MathText :text="choice.text" />
          <TaskFigure
            v-if="task.figures?.[choice.label]"
            :figure="task.figures[choice.label]!"
            :range="range"
            :span="span"
          />
        </span>
        <span v-if="markOf(choice.label)" class="sheet-task__sign" aria-hidden="true">
          {{ markOf(choice.label) === 'correct' ? '✓' : '✗' }}
        </span>
      </button>
    </div>
    <TrueFalseTable
      v-else-if="format === 'prawda-falsz'"
      :choices="choices"
      :picked="marks"
      :answer="given.checked?.answer"
      @pick="(index, mark) => setAnswer(withTrueFalse(given.answer, choices.length, index, mark))"
    />
    <MatchingTable
      v-else-if="format === 'dobieranie'"
      :choices="choices"
      :connector="task.connector ?? ''"
      :picked="given.answer"
      :answer="given.checked?.answer"
      @pick="(label) => setAnswer(withMatching(given.answer, label))"
    />
    <p v-else-if="given.checked?.photo && !photo" class="sheet-task__hint">
      Twoja odpowiedź to zdjęcie rozwiązania.
    </p>
    <p v-else-if="given.checked?.chat" class="sheet-task__hint">
      Twoja odpowiedź to opis rozwiązania na czacie.
    </p>
    <div v-else-if="results.length && !photo" class="sheet-task__open">
      <p class="sheet-task__hint">Rozwiąż na kartce i wpisz wynik końcowy.</p>
      <AnswerInput
        v-for="(result, index) in results"
        :key="index"
        :model-value="given.answers[index] ?? ''"
        :readable="given.readable[index] ?? null"
        :kind="result.kind"
        :exam="task.exam"
        :topic="task.topic"
        :label="label(index)"
        :disabled="given.checked !== undefined || busy"
        :correct="resultCorrect"
        @update:model-value="(value) => setField(index, 'answers', value)"
        @update:readable="(value) => setField(index, 'readable', value)"
      />
    </div>
    <p v-else-if="!photo" class="sheet-task__hint">
      To zadanie na dowodzenie. Rozwiąż je na kartce.
      <template v-if="!checking">
        Po oddaniu arkusza pokażesz rozwiązanie Konduktorowi, który przyzna punkty.
      </template>
    </p>
    <PhotoAnswer
      v-if="format === 'otwarte' && checking"
      v-model="photo"
      :disabled="given.checked !== undefined || busy"
      :proof="!results.length"
      chat
      @write="emit('write')"
    />
  </article>
</template>

<style scoped>
/* Bez minmax(0, …) szeroka tabela rozpychała kartę poza ekran telefonu zamiast się przewijać. */
.sheet-task {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.5rem;
}

.sheet-task__content {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.75rem;
  font-size: clamp(1.125rem, 1.05rem + 0.3vw, 1.25rem);
  line-height: 1.55;
}

.sheet-task__content--short {
  font-size: clamp(1.5rem, 1.1rem + 1.8vw, 2.25rem);
  font-weight: 650;
  letter-spacing: -0.01em;
  line-height: 1.3;
}

.sheet-task__instruction {
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-weight: 600;
  letter-spacing: 0;
  line-height: 1.45;
}

.sheet-task__choices {
  display: grid;
  gap: 0.6rem;
}

.sheet-task__choices--pairs {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.sheet-task__choice {
  display: grid;
  grid-template-columns: 1.75rem minmax(0, 1fr);
  align-items: start;
  gap: 0.6rem;
  min-height: 3.25rem;
  padding: 0.8rem 1rem;
  border: 2px solid transparent;
  border-radius: 0.8rem;
  background: var(--ground);
  color: var(--ink);
  font: inherit;
  font-size: 1.125rem;
  text-align: left;
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    background-color 0.15s ease;
}

.sheet-task__choice:hover:enabled:not([aria-pressed='true']) {
  border-color: var(--ink-soft);
}

.sheet-task__choice[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--surface);
}

.sheet-task__choice:disabled {
  cursor: default;
}

.sheet-task__choice--correct,
.sheet-task__choice--wrong {
  --result: var(--correct);

  grid-template-columns: 1.75rem minmax(0, 1fr) auto;
}

.sheet-task__choice--wrong {
  --result: var(--danger);
}

.sheet-task__choice--correct,
.sheet-task__choice--wrong,
.sheet-task__choice--correct[aria-pressed='true'],
.sheet-task__choice--wrong[aria-pressed='true'] {
  border-color: var(--result);
}

/* Kafelek z pary ma pół szerokości, więc znak stoi pod literą. */
.sheet-task__choices--pairs .sheet-task__choice {
  grid-template-columns: 1.75rem minmax(0, 1fr);
}

.sheet-task__choices--pairs .sheet-task__sign {
  grid-column: 1;
}

/* Na wąskim telefonie litera stoi nad odpowiedzią, bo obok niej nie mieściły się dłuższe słowa. */
@media (max-width: 26rem) {
  .sheet-task__choices--pairs .sheet-task__choice {
    grid-template-columns: minmax(0, 1fr);
    align-content: start;
    gap: 0.25rem;
    padding-inline: 0.5rem;
    font-size: 1rem;
  }
}

.sheet-task__sign {
  display: grid;
  place-items: center;
  width: 1.75rem;
  height: 1.75rem;
  border-radius: 999px;
  background: var(--result);
  color: var(--surface);
  font-weight: 800;
}

.sheet-task__choice-body {
  display: grid;
  gap: 0.5rem;
  min-width: 0;
}

.sheet-task__open {
  display: grid;
  gap: 1rem;
}

.sheet-task__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}
</style>
