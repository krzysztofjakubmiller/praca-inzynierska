<script setup lang="ts">
import { computed } from 'vue'
import { EXAMS } from '@/config/exams'
import { hardestWin, inSolvingOrder, longestStreak, outcome, quickTasks } from '@/sheetAnalysis'
import { finalPoints, formatTime, sheetTitle, type SheetResult } from '@/sheets'
import { plural } from '@/utils/plural'

const props = defineProps<{ result: SheetResult; points: number }>()

const exam = computed(() => EXAMS.find((item) => item.id === props.result.exam)!.name)
// Od ostatniego rozwiązanego zadania, bo na poziomym bilecie jest ono na górze kodu.
const bars = computed(() => inSolvingOrder(props.result.tasks).reverse())

const facts = computed(() => {
  const { tasks, minutes, used_seconds } = props.result
  const list: { value: string; note: string }[] = []
  const streak = longestStreak(tasks)
  if (streak > 1) {
    const word = plural(streak, ['zadanie', 'zadania', 'zadań'])
    list.push({ value: `${streak}`, note: `${word} z rzędu na komplet punktów` })
  }
  const fastest = quickTasks(tasks)[0]
  if (fastest) list.push({ value: formatTime(fastest.seconds), note: 'najszybsze zadanie' })
  const spare = Math.floor(minutes - used_seconds / 60)
  if (spare > 0) list.push({ value: `${spare} min`, note: 'zapasu do końca' })
  const hardest = hardestWin(tasks)
  if (hardest) list.push({ value: formatTime(hardest.seconds), note: 'najdłużej, ale do skutku' })
  return list.slice(0, 3)
})

function length(task: SheetResult['tasks'][number]): string {
  return `${30 + (70 * finalPoints(task)) / task.max_points}%`
}
</script>

<template>
  <div class="ticket-box">
    <div class="ticket">
      <div class="ticket__text">
        <p class="ticket__exam">{{ exam }}</p>
        <p>{{ sheetTitle(result) }}</p>
        <p class="ticket__date">
          {{ new Date(result.finished_at).toLocaleDateString('pl-PL', { dateStyle: 'long' }) }}
        </p>
        <p class="ticket__score">
          {{ points }}<small> / {{ result.max_points }} pkt</small>
        </p>
        <ul class="ticket__facts">
          <li v-for="fact in facts" :key="fact.note">
            <strong>{{ fact.value }}</strong> {{ fact.note }}
          </li>
        </ul>
        <p class="ticket__site">matmapokolei.pl</p>
      </div>
      <div class="ticket__code" role="img" aria-label="Kod biletu ułożony z zadań arkusza">
        <span
          v-for="task in bars"
          :key="task.task_id"
          class="ticket__bar"
          :class="`ticket__bar--${outcome(task)}`"
          :style="{ flexGrow: Math.max(task.seconds, 1), '--length': length(task) }"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.ticket-box {
  container-type: inline-size;
  padding: clamp(0.875rem, 0.5rem + 2vw, 1.75rem);
  border-radius: var(--radius-small);
  background: var(--exam);
}

/* Na wąskim ekranie bilet jest pionowy, z kodem na dole. Na szerokim (tablet, rozłożony telefon)
   poziomy: tekst zajmuje cztery piąte, a kod stoi po prawej. */
.ticket {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  border-radius: 1rem;
  background: var(--surface);
}

.ticket__text {
  display: flex;
  flex-direction: column;
  padding: 1.25rem;
}

.ticket__exam {
  font-weight: 700;
}

.ticket__date,
.ticket__site {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.ticket__score {
  margin-block: 1rem;
  font-size: 5rem;
  font-weight: 850;
  font-stretch: 78%;
  line-height: 1;
}

.ticket__score small {
  font-size: 1.375rem;
}

.ticket__facts {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.75rem;
  margin: 0 0 1.25rem;
  padding: 0;
  color: var(--ink-soft);
  font-size: 0.875rem;
  line-height: 1.25;
  list-style: none;
}

.ticket__facts strong {
  display: block;
  color: var(--ink);
  font-size: 1.5rem;
  font-weight: 850;
  font-stretch: 80%;
}

.ticket__site {
  margin-top: auto;
}

.ticket__code {
  position: relative;
  display: flex;
  flex-direction: row-reverse;
  align-items: flex-end;
  gap: 2px;
  height: 8rem;
  padding: 1.25rem;
  border-top: 2px dashed var(--map-outline);
}

/* Wycięcia na końcach linii oddzierania, w kolorze tła pod biletem. */
.ticket__code::before,
.ticket__code::after {
  content: '';
  position: absolute;
  top: -1px;
  left: 0;
  width: 1.5rem;
  height: 1.5rem;
  border-radius: 50%;
  background: var(--exam);
  translate: -50% -50%;
}

.ticket__code::after {
  left: 100%;
}

.ticket__bar {
  flex: 1 1 0;
  min-width: 1px;
  height: var(--length);
  background: var(--ink);
}

.ticket__bar--partial {
  background: var(--line-1);
}

.ticket__bar--none {
  background: var(--danger);
}

@container (min-width: 30rem) {
  .ticket {
    grid-template-columns: minmax(0, 4fr) minmax(0, 1fr);
    min-height: 22rem;
  }

  .ticket__score {
    font-size: 7rem;
  }

  .ticket__facts {
    font-size: 0.9375rem;
  }

  .ticket__code {
    flex-direction: column;
    height: auto;
    padding: 1.25rem 1rem;
    border-top: 0;
    border-left: 2px dashed var(--map-outline);
  }

  .ticket__code::before,
  .ticket__code::after {
    top: 0;
    left: -1px;
  }

  .ticket__code::after {
    top: 100%;
  }

  .ticket__bar {
    min-width: 0;
    min-height: 1px;
    width: var(--length);
    height: auto;
  }
}

@media print {
  .ticket {
    min-height: 0;
  }

  .ticket__score {
    margin-block: 0.5rem;
    font-size: 5rem;
  }
}
</style>
