<script setup lang="ts">
import { computed } from 'vue'
import { outcome } from '@/sheetAnalysis'
import { finalPoints, formatTime, taskNumber, type SheetResult } from '@/sheets'

const props = defineProps<{ result: SheetResult; width: number }>()

const LEFT = 26
const TOP = 8
const BOTTOM = 150
// Tyle pikseli potrzebuje numer zadania, np. „12.1”.
const LABEL = 26

const step = computed(() => (props.width - LEFT) / props.result.tasks.length)
const bar = computed(() => Math.min(16, step.value - 2))
const longest = computed(() =>
  Math.max(60, ...props.result.tasks.flatMap((task) => [task.seconds, task.plan_seconds])),
)
const every = computed(() => Math.ceil(LABEL / step.value))
const ticks = computed(() => {
  const minutes = longest.value / 60
  const gap = [1, 2, 5, 10, 20, 30, 60].find((value) => minutes / value <= 4) ?? 60
  return Array.from({ length: Math.floor(minutes / gap) + 1 }, (_, index) => index * gap)
})

const y = (seconds: number) => BOTTOM - (seconds / longest.value) * (BOTTOM - TOP)
const middle = (index: number) => LEFT + (index + 0.5) * step.value

const summary = computed(
  () =>
    'Czas przy zadaniach: ' +
    props.result.tasks.map((task) => `${taskNumber(task)} ${formatTime(task.seconds)}`).join(', '),
)
</script>

<template>
  <svg class="chart" :viewBox="`0 0 ${width} ${BOTTOM + 20}`" role="img" :aria-label="summary">
    <g v-for="minutes in ticks" :key="`m${minutes}`">
      <line
        class="times__grid"
        :x1="LEFT"
        :x2="width"
        :y1="y(minutes * 60)"
        :y2="y(minutes * 60)"
      />
      <text :x="LEFT - 7" :y="y(minutes * 60) + 4" text-anchor="end">{{ minutes }}</text>
    </g>
    <g v-for="(task, index) in result.tasks" :key="task.task_id">
      <rect
        class="times__bar"
        :class="`times__bar--${outcome(task)}`"
        :x="middle(index) - bar / 2"
        :y="y(task.seconds)"
        :width="bar"
        :height="BOTTOM - y(task.seconds)"
        rx="2"
      />
      <line
        class="times__plan"
        :x1="middle(index) - step / 2 + 1"
        :x2="middle(index) + step / 2 - 1"
        :y1="y(task.plan_seconds)"
        :y2="y(task.plan_seconds)"
      />
      <text v-if="index % every === 0" :x="middle(index)" :y="BOTTOM + 16" text-anchor="middle">
        {{ taskNumber(task) }}
      </text>
      <title>
        Zadanie {{ taskNumber(task) }}: {{ formatTime(task.seconds) }}, plan
        {{ formatTime(task.plan_seconds) }}, {{ finalPoints(task) }}/{{ task.max_points }} pkt
      </title>
    </g>
  </svg>
</template>

<style scoped>
.times__grid {
  stroke: var(--hairline);
}

.times__bar--full {
  fill: var(--exam);
}

.times__bar--partial {
  fill: var(--line-1);
}

.times__bar--none {
  fill: var(--surface);
  stroke: var(--danger);
  stroke-width: 1.5;
}

.times__plan {
  stroke: var(--ink);
  stroke-width: 2;
}
</style>
