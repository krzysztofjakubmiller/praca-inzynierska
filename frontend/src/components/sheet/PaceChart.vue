<script setup lang="ts">
import { computed } from 'vue'
import { outcome, paceStops } from '@/sheetAnalysis'
import { finalPoints, formatTime, taskNumber, type SheetResult } from '@/sheets'

const props = defineProps<{ result: SheetResult; width: number }>()

const LEFT = 26
const RIGHT = 12
const TOP = 14
const BOTTOM = 196

const stops = computed(() => paceStops(props.result.tasks))
const total = computed(() => stops.value[stops.value.length - 1]?.seconds ?? 0)
const exam = computed(() => props.result.minutes * 60)
const end = computed(() => Math.max(exam.value, total.value))

const x = (seconds: number) => LEFT + (seconds / end.value) * (props.width - LEFT - RIGHT)
const y = (points: number) => BOTTOM - (points / props.result.max_points) * (BOTTOM - TOP)

const path = computed(
  () =>
    `M${x(0)} ${y(0)}` +
    stops.value.map((stop) => `L${x(stop.seconds)} ${y(stop.points)}`).join(''),
)
const pointTicks = computed(() =>
  [0, 0.5, 1].map((part) => Math.round(part * props.result.max_points)),
)
const hourTicks = computed(() => {
  const step = end.value > 2 * 3600 ? 3600 : 1800
  return Array.from({ length: Math.floor(end.value / step) + 1 }, (_, index) => index * step)
})

const summary = computed(
  () =>
    `Punkty w czasie: ${stops.value[stops.value.length - 1]?.points ?? 0} z ` +
    `${props.result.max_points} pkt po ${formatTime(total.value)} przy zadaniach.`,
)

function minutes(seconds: number): string {
  return `${Math.floor(seconds / 3600)}:${String((seconds % 3600) / 60).padStart(2, '0')}`
}
</script>

<template>
  <svg class="chart" :viewBox="`0 0 ${width} ${BOTTOM + 24}`" role="img" :aria-label="summary">
    <g v-for="points in pointTicks" :key="`p${points}`">
      <line class="pace__grid" :x1="LEFT" :x2="width - RIGHT" :y1="y(points)" :y2="y(points)" />
      <text :x="LEFT - 7" :y="y(points) + 4" text-anchor="end">{{ points }}</text>
    </g>
    <text
      v-for="seconds in hourTicks"
      :key="`h${seconds}`"
      :x="x(seconds)"
      :y="BOTTOM + 18"
      text-anchor="middle"
    >
      {{ minutes(seconds) }}
    </text>
    <line class="pace__plan" :x1="x(0)" :y1="y(0)" :x2="x(exam)" :y2="y(result.max_points)" />
    <path class="pace__line" :d="path" pathLength="1" />
    <circle
      v-for="stop in stops"
      :key="stop.task.task_id"
      class="pace__stop"
      :class="`pace__stop--${outcome(stop.task)}`"
      :cx="x(stop.seconds)"
      :cy="y(stop.points)"
      r="4"
    >
      <title>
        Zadanie {{ taskNumber(stop.task) }}: {{ finalPoints(stop.task) }}/{{
          stop.task.max_points
        }}
        pkt, {{ formatTime(stop.task.seconds) }}
      </title>
    </circle>
  </svg>
</template>

<style scoped>
.pace__grid {
  stroke: var(--hairline);
}

.pace__plan {
  stroke: var(--map-outline);
  stroke-width: 2;
  stroke-dasharray: 3 5;
  stroke-linecap: round;
}

.pace__line {
  fill: none;
  stroke: var(--exam);
  stroke-width: 4;
  stroke-linejoin: round;
  stroke-linecap: round;
}

.pace__stop {
  stroke: var(--surface);
  stroke-width: 1.5;
}

.pace__stop--full {
  fill: var(--exam);
}

.pace__stop--partial {
  fill: var(--line-1);
  stroke: var(--ink);
}

.pace__stop--none {
  fill: var(--surface);
  stroke: var(--danger);
  stroke-width: 2.5;
}

/* Trasa rysuje się po wejściu na stronę; na wydruku i przy ograniczonym ruchu jest od razu. */
@media screen and (prefers-reduced-motion: no-preference) {
  .pace__line {
    stroke-dasharray: 1;
    animation: pace-draw 1.8s ease-out both;
  }

  .pace__stop {
    animation: pace-show 0.4s 1.5s both;
  }
}

@keyframes pace-draw {
  from {
    stroke-dashoffset: 1;
  }
  to {
    stroke-dashoffset: 0;
  }
}

@keyframes pace-show {
  from {
    opacity: 0;
  }
}
</style>
