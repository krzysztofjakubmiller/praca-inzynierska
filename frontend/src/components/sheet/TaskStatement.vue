<script setup lang="ts">
import { computed } from 'vue'
import TaskFigure from '@/components/figures/TaskFigure.vue'
import MatchingTable from '@/components/task/MatchingTable.vue'
import MathText from '@/components/task/MathText.vue'
import TrueFalseTable from '@/components/task/TrueFalseTable.vue'
import { coordinatePlaneSpan, numberLineRange } from '@/figures'
import { splitInstructions } from '@/practice'
import type { SheetResultTask } from '@/sheets'

// Treść zadania w podsumowaniu arkusza, bez pól do odpowiadania.
const props = defineProps<{
  task: Pick<SheetResultTask, 'content' | 'answer_format' | 'choices' | 'connector' | 'figures'>
}>()

const choices = computed(() =>
  Object.entries(props.task.choices ?? {}).map(([label, text]) => ({ label, text })),
)
const all = computed(() => Object.values(props.task.figures ?? {}))
const range = computed(() => numberLineRange(all.value))
const span = computed(() => coordinatePlaneSpan(all.value))
</script>

<template>
  <div class="statement">
    <MathText
      v-for="(part, index) in splitInstructions(task.content)"
      :key="index"
      :text="part.text"
      :class="{ statement__instruction: part.instruction }"
    />
    <div v-if="task.figures?.content" class="statement__figure">
      <TaskFigure :figure="task.figures.content" :range="range" :span="span" />
    </div>

    <ul
      v-if="task.answer_format === 'wielokrotny-wybor' || task.answer_format === 'dwa-wybory'"
      class="statement__choices"
    >
      <li v-for="choice in choices" :key="choice.label">
        <strong>{{ choice.label }}.</strong>
        <span>
          <MathText :text="choice.text" />
          <span v-if="task.figures?.[choice.label]" class="statement__figure">
            <TaskFigure :figure="task.figures[choice.label]!" :range="range" :span="span" />
          </span>
        </span>
      </li>
    </ul>
    <TrueFalseTable v-else-if="task.answer_format === 'prawda-falsz'" :choices="choices" />
    <MatchingTable
      v-else-if="task.answer_format === 'dobieranie'"
      :choices="choices"
      :connector="task.connector ?? ''"
    />
  </div>
</template>

<style scoped>
.statement {
  display: grid;
  gap: 0.6rem;
}

.statement__instruction {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.statement__figure {
  display: block;
  max-width: 24rem;
}

.statement__choices {
  display: grid;
  gap: 0.35rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.statement__choices li {
  display: flex;
  gap: 0.5rem;
}
</style>
