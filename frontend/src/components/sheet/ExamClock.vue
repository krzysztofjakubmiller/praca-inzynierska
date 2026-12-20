<script setup lang="ts">
import { computed, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { clockArcs, outcome } from '@/sheetAnalysis'
import { finalPoints, formatTime, taskNumber, type SheetResult } from '@/sheets'

const props = defineProps<{ result: SheetResult; points: number }>()

const CENTER = 200
const OUTER = 176
const INNER = 112
// Odsunięcie łuku od granicy zadania i grubość ramki wybranego zadania, w jednostkach rysunku.
const GAP = 1.5
const FRAME = 4

const picked = ref(0)
// Zmiana klucza tworzy łuki od nowa, więc animacja rusza od początku.
const replay = ref(0)

const arcs = computed(() => clockArcs(props.result.tasks, props.result.minutes * 60))
const used = computed(() => arcs.value[arcs.value.length - 1]?.to ?? 0)
const pickedArc = computed(() => arcs.value[picked.value]!)
const current = computed(() => pickedArc.value.task)
const ticks = computed(() => {
  const seconds = props.result.tasks.reduce((sum, task) => sum + task.seconds, 0)
  const minutes = Math.max(props.result.minutes, seconds / 60)
  const step = minutes > 240 ? 60 : 30
  // Ostatnia kreska nie może wejść na zero, które stoi w tym samym miejscu tarczy.
  return Array.from({ length: Math.ceil((minutes - step / 3) / step) }, (_, index) => ({
    minutes: index * step,
    ...point((index * step) / minutes, OUTER + 15),
  }))
})

function point(part: number, radius: number) {
  const angle = part * 2 * Math.PI - Math.PI / 2
  return { x: CENTER + radius * Math.cos(angle), y: CENTER + radius * Math.sin(angle) }
}

// inset to grubość linii rysowanej na łuku. Łuk jest o jej połowę mniejszy z każdej strony, więc
// ramka nie wychodzi na sąsiednie zadania.
function ring(from: number, to: number, inner: number, outer: number, inset = 0): string {
  const low = inner + inset / 2
  const high = outer - inset / 2
  // Krótkie zadania mają mniejszy odstęp, żeby nie zniknęły.
  const gap = Math.min(GAP + inset / 2, ((to - from) * 2 * Math.PI * low) / 3)
  const at = (part: number, side: number, radius: number) => {
    // Ten sam odstęp na każdym promieniu, żeby boki ramki miały jedną grubość.
    const { x, y } = point(part + (side * gap) / (2 * Math.PI * radius), radius)
    return `${x.toFixed(2)} ${y.toFixed(2)}`
  }
  const large = to - from > 0.5 ? 1 : 0
  return (
    `M${at(from, 1, high)}A${high} ${high} 0 ${large} 1 ${at(to, -1, high)}` +
    `L${at(to, -1, low)}A${low} ${low} 0 ${large} 0 ${at(from, 1, low)}Z`
  )
}

// Część punktów to niższy łuk, licząc od środka tarczy.
function height(task: SheetResult['tasks'][number]): number {
  return INNER + ((OUTER - INNER) * finalPoints(task)) / task.max_points
}

function move(step: number) {
  picked.value = (picked.value + step + arcs.value.length) % arcs.value.length
}
</script>

<template>
  <div class="clock">
    <svg
      class="clock__face"
      viewBox="0 0 400 400"
      role="img"
      :aria-label="`${points} z ${result.max_points} pkt. Zadania na tarczy zegara, w kolejności rozwiązywania.`"
    >
      <path v-if="used < 0.98" class="clock__rest" :d="ring(used, 1, INNER + 29, INNER + 35)" />
      <text
        v-for="tick in ticks"
        :key="tick.minutes"
        class="clock__tick"
        :x="tick.x"
        :y="tick.y + 5"
      >
        {{ tick.minutes }}
      </text>
      <g :key="replay">
        <g
          v-for="(arc, index) in arcs"
          :key="arc.task.task_id"
          class="clock__task"
          :class="`clock__task--${outcome(arc.task)}`"
          :style="{ animationDelay: `${(arc.from / (used || 1)) * 2}s` }"
          @click="picked = index"
        >
          <path
            class="clock__back"
            :d="ring(arc.from, arc.to, INNER, OUTER, outcome(arc.task) === 'none' ? 2 : 0)"
          />
          <path
            v-if="finalPoints(arc.task) > 0"
            class="clock__points"
            :d="ring(arc.from, arc.to, INNER, height(arc.task))"
          />
        </g>
      </g>
      <path
        class="clock__frame"
        :stroke-width="FRAME"
        :d="ring(pickedArc.from, pickedArc.to, INNER, OUTER, FRAME)"
      />
      <text class="clock__score" :x="CENTER" y="214">{{ points }}</text>
      <text class="clock__max" :x="CENTER" y="244">z {{ result.max_points }} pkt</text>
    </svg>

    <div class="clock__info">
      <button type="button" class="clock__move" aria-label="Poprzednie zadanie" @click="move(-1)">
        <AppIcon name="chevron-left" class="clock__icon" />
      </button>
      <p class="clock__about" aria-live="polite">
        <strong>Zad. {{ taskNumber(current) }}, {{ current.topic_name }}</strong>
        <span>
          {{ finalPoints(current) }}/{{ current.max_points }} pkt ·
          {{ formatTime(current.seconds) }}, plan {{ formatTime(current.plan_seconds) }}
        </span>
      </p>
      <button type="button" class="clock__move" aria-label="Następne zadanie" @click="move(1)">
        <AppIcon name="chevron-right" class="clock__icon" />
      </button>
    </div>
    <button type="button" class="button button--quiet clock__replay" @click="replay++">
      Odtwórz jeszcze raz
    </button>
  </div>
</template>

<style scoped>
.clock {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.75rem;
}

.clock__face {
  width: 100%;
  max-width: 28rem;
  height: auto;
  margin-inline: auto;
}

.clock__rest,
.clock__task--partial .clock__back {
  fill: var(--track);
}

.clock__task {
  cursor: pointer;
}

.clock__task--full .clock__back {
  fill: none;
}

.clock__task--none .clock__back {
  fill: var(--surface);
  stroke: var(--ink-soft);
  stroke-width: 2;
}

.clock__task--full .clock__points {
  fill: var(--exam);
}

.clock__task--partial .clock__points {
  fill: var(--line-1);
}

.clock__frame {
  fill: none;
  stroke: var(--ink);
  pointer-events: none;
}

.clock__tick,
.clock__score,
.clock__max {
  fill: var(--ink-soft);
  font-weight: 650;
  text-anchor: middle;
}

.clock__tick {
  font-size: 15px;
}

.clock__max {
  font-size: 19px;
}

.clock__score {
  fill: var(--ink);
  font-size: 92px;
  font-weight: 850;
  font-stretch: 78%;
}

.clock__info {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  min-height: 4.5rem;
  border-radius: 1rem;
  background: var(--ground);
}

.clock__about {
  display: grid;
  padding-block: 0.6rem;
  text-align: center;
  line-height: 1.35;
}

.clock__about span {
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-variant-numeric: tabular-nums;
}

.clock__move {
  display: grid;
  place-items: center;
  width: 3rem;
  height: 100%;
  min-height: 2.75rem;
  border: 0;
  border-radius: inherit;
  background: none;
  color: inherit;
  cursor: pointer;
}

.clock__icon {
  width: 1.25rem;
  height: 1.25rem;
}

.clock__replay {
  justify-self: center;
}

@media screen and (prefers-reduced-motion: no-preference) {
  .clock__task {
    animation: clock-show 0.35s both;
  }
}

@keyframes clock-show {
  from {
    opacity: 0;
  }
}

@media print {
  .clock__face {
    max-width: 16rem;
  }

  .clock__frame,
  .clock__info,
  .clock__replay {
    display: none;
  }
}
</style>
