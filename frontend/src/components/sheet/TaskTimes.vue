<script setup lang="ts">
import { computed } from 'vue'
import { longestTasks, outcome, quickTasks } from '@/sheetAnalysis'
import { finalPoints, formatTime, taskNumber, type SheetResultTask } from '@/sheets'

const props = defineProps<{ tasks: SheetResultTask[] }>()

const groups = computed(() =>
  [
    { title: 'Szybko i na komplet punktów', tasks: quickTasks(props.tasks) },
    { title: 'Tu poszło najwięcej czasu', tasks: longestTasks(props.tasks) },
  ].filter((group) => group.tasks.length),
)
// Wspólna skala obu grup, żeby długości pasków dało się porównać.
const scale = computed(() =>
  Math.max(
    ...groups.value.flatMap((group) =>
      group.tasks.flatMap((task) => [task.seconds, task.plan_seconds]),
    ),
  ),
)

function width(seconds: number): string {
  return `${(seconds / scale.value) * 100}%`
}

function compared(task: SheetResultTask): string {
  const difference = Math.round(task.seconds - task.plan_seconds)
  if (difference === 0) return 'równo z planem'
  return `${formatTime(Math.abs(difference))} ${difference > 0 ? 'ponad plan' : 'szybciej niż plan'}`
}
</script>

<template>
  <div class="times">
    <section v-for="group in groups" :key="group.title" class="times__group">
      <h3 class="times__title">{{ group.title }}</h3>
      <ul class="times__list">
        <li v-for="task in group.tasks" :key="task.task_id">
          <p class="times__row">
            <strong>Zad. {{ taskNumber(task) }}, {{ task.topic_name }}</strong>
            <strong class="times__time">{{ formatTime(task.seconds) }}</strong>
          </p>
          <div class="times__bar" aria-hidden="true">
            <span
              class="times__used"
              :class="`times__used--${outcome(task)}`"
              :style="{ width: width(task.seconds) }"
            />
            <span class="times__plan" :style="{ left: width(task.plan_seconds) }" />
          </div>
          <p class="times__row times__note">
            <span>{{ finalPoints(task) }}/{{ task.max_points }} pkt</span>
            <span>{{ compared(task) }}</span>
          </p>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.times {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr));
  gap: 1.5rem 2rem;
}

.times__title {
  margin-bottom: 0.75rem;
  font-size: 1.0625rem;
  font-weight: 750;
}

.times__list {
  display: grid;
  gap: 1rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.times__row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  font-size: 0.9375rem;
}

.times__time {
  font-variant-numeric: tabular-nums;
}

.times__note {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.times__bar {
  position: relative;
  height: 1rem;
  margin-block: 0.4rem;
  border-radius: 0.3rem;
  background: var(--track);
}

.times__used {
  display: block;
  height: 100%;
  border-radius: inherit;
}

.times__used--full {
  background: var(--exam);
}

.times__used--partial {
  background: var(--line-1);
}

.times__used--none {
  border: 2px solid var(--ink-soft);
  background: var(--surface);
}

.times__plan {
  position: absolute;
  top: -0.25rem;
  width: 3px;
  height: 1.5rem;
  border-radius: 2px;
  background: var(--ink);
  translate: -50%;
}
</style>
