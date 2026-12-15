<script setup lang="ts">
import { computed } from 'vue'
import TaskFigure from '@/components/figures/TaskFigure.vue'
import AnswerInput from '@/components/task/AnswerInput.vue'
import MatchingTable from '@/components/task/MatchingTable.vue'
import MathText from '@/components/task/MathText.vue'
import TrueFalseTable from '@/components/task/TrueFalseTable.vue'
import { coordinatePlaneSpan, numberLineRange } from '@/figures'
import {
  isShortContent,
  splitInstructions,
  withChoice,
  withMatching,
  withTrueFalse,
  type PracticeTask,
} from '@/practice'
import type { SheetGiven } from '@/sheets'

// Zadanie w arkuszu: tylko treść i odpowiedź, bez sprawdzania, jak na egzaminie. Odpowiedź
// można zmieniać do oddania arkusza.
const props = defineProps<{ task: PracticeTask }>()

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
        :aria-pressed="given.answer.includes(choice.label)"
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
      </button>
    </div>
    <TrueFalseTable
      v-else-if="format === 'prawda-falsz'"
      :choices="choices"
      :picked="marks"
      @pick="(index, mark) => setAnswer(withTrueFalse(given.answer, choices.length, index, mark))"
    />
    <MatchingTable
      v-else-if="format === 'dobieranie'"
      :choices="choices"
      :connector="task.connector ?? ''"
      :picked="given.answer"
      @pick="(label) => setAnswer(withMatching(given.answer, label))"
    />
    <div v-else-if="results.length" class="sheet-task__open">
      <p class="sheet-task__hint">Rozwiąż na kartce i wpisz wynik końcowy.</p>
      <AnswerInput
        v-for="(result, index) in results"
        :key="index"
        :model-value="given.answers[index] ?? ''"
        :readable="given.readable[index] ?? null"
        :kind="result.kind"
        :label="label(index)"
        @update:model-value="(value) => setField(index, 'answers', value)"
        @update:readable="(value) => setField(index, 'readable', value)"
      />
    </div>
    <p v-else class="sheet-task__hint">
      To zadanie na dowodzenie. Rozwiąż je na kartce. Po oddaniu arkusza wyślesz zdjęcie
      rozwiązania konduktorowi, który przyzna punkty.
    </p>
  </article>
</template>

<style scoped>
.sheet-task {
  display: grid;
  gap: 1.5rem;
}

.sheet-task__content {
  display: grid;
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

.sheet-task__choice:hover {
  border-color: var(--ink-soft);
}

.sheet-task__choice[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--surface);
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
