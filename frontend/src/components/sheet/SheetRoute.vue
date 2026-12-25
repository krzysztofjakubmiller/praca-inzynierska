<script setup lang="ts">
import { computed } from 'vue'
import type { Exam } from '@/config/exams'
import { signed } from '@/stats/sheetStats'
import { daysBetween, longDate, type SheetScore } from '@/stats/stats'
import { plural } from '@/utils/plural'

// Czas biegnie w dół, a wynik w prawo: im lepszy arkusz, tym dalej na prawo stoi jego stacja.
const props = defineProps<{
  scores: readonly SheetScore[]
  target: number | null
  examId: Exam['id']
  examDate: string
  today: string
  width: number
}>()

const PASS = 30
const SIDE = 14
const FIRST = 78
// Tyle tor biegnie prosto przy stacji, żeby skręt nie wszedł na jej podpis.
const STRAIGHT = 44

const x = (percent: number) => SIDE + (percent / 100) * (props.width - 2 * SIDE)

const best = computed(() => Math.max(...props.scores.map((score) => score.percent)))

const stops = computed(() => {
  let y = FIRST
  return props.scores.map((score, index) => {
    const before = props.scores[index - 1]
    // Dłuższa przerwa to dłuższy odcinek, ale długa przerwa nie rozciąga strony bez końca.
    if (before) y += Math.min(200, 122 + 2 * daysBetween(before.date, score.date))
    return {
      ...score,
      x: x(score.percent),
      y,
      change: before ? score.percent - before.percent : undefined,
      best: props.scores.length > 1 && score.percent === best.value,
    }
  })
})

const last = computed(() => stops.value[stops.value.length - 1]!)
const end = computed(() => ({
  x: x(props.target ?? last.value.percent),
  y: last.value.y + 130,
}))
const left = computed(() => Math.max(0, daysBetween(props.today, props.examDate)))

function track(from: { x: number; y: number }, to: { x: number; y: number }) {
  const straight = Math.max(STRAIGHT, (to.y - from.y - Math.abs(to.x - from.x)) / 2)
  return `M${from.x} ${from.y}V${from.y + straight}L${to.x} ${to.y - straight}V${to.y}`
}

const tracks = computed(() =>
  stops.value.slice(1).map((stop, index) => track(stops.value[index]!, stop)),
)

// Podpis stoi po tej stronie stacji, gdzie jest więcej miejsca.
function labelPlace(point: { x: number; y: number }) {
  const place =
    point.x < props.width / 2
      ? { left: `${point.x + 18}px` }
      : { right: `${props.width - point.x + 18}px`, textAlign: 'right' as const }
  return { ...place, top: `${point.y}px` }
}
</script>

<template>
  <div class="route" :style="{ height: `${end.y + 40}px` }">
    <svg class="chart route__map" :viewBox="`0 0 ${width} ${end.y + 40}`" aria-hidden="true">
      <template v-if="examId !== 'e8'">
        <line class="route__pass" :x1="x(PASS)" :x2="x(PASS)" y1="18" :y2="end.y" />
        <text :x="x(PASS)" y="12" text-anchor="middle">próg {{ PASS }}%</text>
      </template>
      <template v-if="target">
        <line class="route__target" :x1="x(target)" :x2="x(target)" y1="36" :y2="end.y" />
        <text class="chart__strong" :x="x(target)" y="30" text-anchor="middle">
          cel {{ target }}%
        </text>
      </template>
      <path class="route__ahead" :d="track(last, end)" />
      <path
        v-for="(path, index) in tracks"
        :key="index"
        class="chart__ink-line"
        :d="path"
        stroke-width="8"
      />
      <circle class="chart__today" :cx="last.x" :cy="last.y" r="14" />
      <circle
        v-for="stop in stops"
        :key="stop.id"
        class="chart__station route__station"
        :cx="stop.x"
        :cy="stop.y"
        r="8"
      />
      <circle
        class="route__exam"
        :cx="end.x"
        :cy="end.y"
        r="11"
        :style="{ fill: `var(--exam-${examId})` }"
      />
    </svg>

    <ol class="route__list">
      <li v-for="stop in stops" :key="stop.id" class="route__label" :style="labelPlace(stop)">
        <RouterLink :to="{ name: 'sheet-result', params: { exam: examId, id: stop.id } }">
          <span class="route__result">
            <strong>{{ stop.percent }}%</strong>
            <span
              v-if="stop.change !== undefined"
              :class="{ route__up: stop.change > 0, route__down: stop.change < 0 }"
            >
              {{ signed(stop.change) }}
            </span>
          </span>
          <span class="route__name">{{ stop.name }}</span>
          <span class="route__date">
            {{ longDate(stop.date) }}<template v-if="stop.best"> · najlepszy</template>
          </span>
        </RouterLink>
      </li>
      <li class="route__label" :style="labelPlace(end)">
        <span class="route__name">{{ examId === 'e8' ? 'Egzamin' : 'Matura' }}</span>
        <span class="route__date">za {{ left }} {{ plural(left, ['dzień', 'dni', 'dni']) }}</span>
      </li>
    </ol>
  </div>
</template>

<style scoped>
.route {
  position: relative;
}

.route__map {
  position: absolute;
  inset: 0;
}

.route__pass,
.route__target {
  stroke: var(--map-outline);
  stroke-dasharray: 3 4;
}

.route__target {
  stroke: var(--ink);
  stroke-dasharray: 6 4;
}

.route__ahead {
  fill: none;
  stroke: var(--map-outline);
  stroke-width: 4;
  stroke-dasharray: 1 9;
  stroke-linecap: round;
}

.route__station {
  stroke-width: 4;
}

.route__exam {
  stroke: var(--ink);
  stroke-width: 3;
}

.route__list {
  margin: 0;
  padding: 0;
  list-style: none;
}

/* Tło podpisu zasłania przerywane linie progu i celu. */
.route__label {
  position: absolute;
  max-width: 11rem;
  padding: 0.1rem 0.3rem;
  background: var(--surface);
  line-height: 1.25;
  transform: translateY(-50%);
}

.route__label a {
  text-decoration: none;
}

.route__label a:hover .route__name {
  text-decoration: underline;
}

.route__result strong {
  font-size: 1.375rem;
  font-weight: 800;
}

.route__result span {
  margin-left: 0.35rem;
  font-weight: 750;
}

.route__up {
  color: var(--correct);
}

.route__down {
  color: var(--danger);
}

.route__name,
.route__date {
  display: block;
}

.route__name {
  font-size: 0.875rem;
  font-weight: 650;
  overflow-wrap: anywhere;
}

.route__date {
  color: var(--ink-soft);
  font-size: 0.8125rem;
}
</style>
