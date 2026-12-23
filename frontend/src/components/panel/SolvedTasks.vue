<script setup lang="ts">
import { savedPassword } from '@/access'
import MathText from '@/components/task/MathText.vue'
import type { SolvedTask } from '@/panel/api'
import { when } from '@/panel/format'
import { formatTime, sheetTitle, taskNumber } from '@/sheets'

defineProps<{ tasks: SolvedTask[] }>()

// Edycja zadania jest w panelu, za hasłem. Korepetytor bez hasła widzi sam numer zadania.
const canEdit = savedPassword() !== null

const MODES: Record<SolvedTask['mode'], string> = {
  arkusz: 'arkusz',
  cwiczenie: 'ćwiczenie',
  losowe: 'losowe',
  powtorka: 'powtórka',
}

function given(task: SolvedTask): string {
  if (task.photo) return 'zdjęcie rozwiązania'
  if (task.chat) return 'opis rozwiązania na czacie'
  if (task.answer_format !== 'otwarte') return task.answer?.split('').join(', ') ?? 'brak'
  const answers = (task.answers ?? []).filter((answer) => answer)
  return answers.map((answer) => `$${answer}$`).join('; ') || 'brak wpisu'
}
</script>

<template>
  <ul class="solved">
    <li v-for="task in tasks" :key="`${task.task_id} ${task.solved_at}`" class="solved__item">
      <span class="solved__head">
        <RouterLink v-if="canEdit" :to="{ name: 'panel-task', params: { id: task.task_id } }">
          {{ sheetTitle(task) }}, zad. {{ taskNumber(task) }}
        </RouterLink>
        <span v-else>{{ sheetTitle(task) }}, zad. {{ taskNumber(task) }}</span>
        <strong>{{ task.points }}/{{ task.max_points }} pkt</strong>
      </span>
      <span>{{ task.topic_name }}</span>
      <span>Odpowiedź: <MathText :text="given(task)" /></span>
      <span class="solved__when">
        {{ when(task.solved_at) }} · {{ MODES[task.mode] }}
        <template v-if="task.seconds !== null"> · {{ formatTime(task.seconds) }}</template>
      </span>
    </li>
  </ul>
</template>

<style scoped>
.solved {
  display: grid;
  margin: 0;
  padding: 0;
  list-style: none;
}

.solved__item {
  display: grid;
  gap: 0.2rem;
  padding-block: 0.75rem;
  border-top: 1px solid var(--hairline);
  overflow-wrap: anywhere;
  font-variant-numeric: tabular-nums;
}

.solved__head {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
}

.solved__head strong {
  white-space: nowrap;
}

.solved__when {
  color: var(--ink-soft);
  font-size: 0.9rem;
}
</style>
