<script setup lang="ts">
import { computed } from 'vue'
import { sizesByTopic, TASK_SIZES, type Analysis, type AnalysisTask } from '@/analysis'
import type { Exam } from '@/config/exams'

const props = defineProps<{
  exam: Exam['id']
  analysis: Analysis
  tasks: AnalysisTask[]
}>()

const decimal = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 1 })

const sum = (tasks: AnalysisTask[]) => tasks.reduce((total, task) => total + task.points, 0)

// Punkty przeliczone na jeden cały arkusz, tak jak w pozostałych wykresach.
const formats = computed(() => {
  const scale = props.analysis.params.full_points / sum(props.tasks)
  return props.analysis.topics
    .map((topic) => {
      const own = props.tasks.filter((task) => task.topic_id === topic.id)
      return {
        name: topic.name,
        closed: sum(own.filter((task) => task.closed)) * scale,
        open: sum(own.filter((task) => !task.closed)) * scale,
      }
    })
    .filter((row) => row.closed + row.open > 0)
    .sort((a, b) => b.closed + b.open - (a.closed + a.open))
})
const formatsMax = computed(() =>
  Math.max(...formats.value.flatMap((row) => [row.closed, row.open])),
)

const sizes = computed(() => sizesByTopic(props.analysis, props.tasks, props.exam))
const limits = computed(() => TASK_SIZES[props.exam])
const pointsRange = (from: number, to: number) => (from === to ? `${from} pkt` : `${from}–${to} pkt`)
</script>

<template>
  <section class="types" aria-labelledby="types-title">
    <h2 id="types-title" class="types__title">Zadania w poszczególnych tematach</h2>

    <div class="types__grid">
      <article class="types__card">
        <h3>Zamknięte i otwarte</h3>
        <p class="types__hint">
          Ile punktów z tematu jest w jednym arkuszu:
          <span class="types__swatch types__swatch--closed" /> w lewo za zadania zamknięte,
          <span class="types__swatch types__swatch--open" /> w prawo za otwarte.
        </p>
        <ul class="sides">
          <li v-for="row in formats" :key="row.name">
            <span class="sides__name">{{ row.name }}</span>
            <span
              class="sides__number"
              role="img"
              :aria-label="`zamknięte: ${decimal.format(row.closed)} pkt`"
              >{{ decimal.format(row.closed) }}</span
            >
            <span class="sides__half sides__half--closed" aria-hidden="true">
              <span :style="{ width: `${(row.closed / formatsMax) * 100}%` }" />
            </span>
            <span class="sides__half sides__half--open" aria-hidden="true">
              <span :style="{ width: `${(row.open / formatsMax) * 100}%` }" />
            </span>
            <span
              class="sides__number sides__number--open"
              role="img"
              :aria-label="`otwarte: ${decimal.format(row.open)} pkt`"
              >{{ decimal.format(row.open) }}</span
            >
          </li>
        </ul>
      </article>

      <article class="types__card">
        <h3>Małe, średnie, duże</h3>
        <p class="types__hint">
          Cały pasek to wszystkie zadania z tematu:
          <span class="sizes__key"
            ><span class="types__swatch sizes__small" /> małe za
            {{ pointsRange(1, limits.medium - 1) }},</span
          >
          <span class="sizes__key"
            ><span class="types__swatch sizes__medium" /> średnie za
            {{ pointsRange(limits.medium, limits.large - 1) }},</span
          >
          <span class="sizes__key"
            ><span class="types__swatch sizes__large" /> duże za {{ limits.large }} pkt i
            więcej.</span
          >
        </p>
        <ul class="sizes">
          <li v-for="row in sizes" :key="row.name">
            <span class="sizes__name">{{ row.name }}</span>
            <span
              class="sizes__bar"
              role="img"
              :aria-label="`małe: ${row.small}, średnie: ${row.medium}, duże: ${row.large}`"
            >
              <span v-if="row.small" class="sizes__small" :style="{ flexGrow: row.small }" />
              <span v-if="row.medium" class="sizes__medium" :style="{ flexGrow: row.medium }" />
              <span v-if="row.large" class="sizes__large" :style="{ flexGrow: row.large }" />
            </span>
          </li>
        </ul>
      </article>
    </div>
  </section>
</template>

<style scoped>
.types {
  display: grid;
  gap: 0.75rem;
  margin-top: 1.5rem;
}

.types__title {
  font-size: 1.375rem;
  font-weight: 750;
}

.types__hint {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.types__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 26rem), 1fr));
  gap: 0.75rem;
}

.types__card {
  display: grid;
  align-content: start;
  gap: 0.5rem;
  min-width: 0;
  padding: 1rem 1.125rem 1.125rem;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.types__card h3 {
  font-size: 1.0625rem;
  font-weight: 700;
}

.types__swatch--open,
.sides__half--open span {
  background: var(--accent);
}

.types__swatch--closed,
.sides__half--closed span {
  background: color-mix(in srgb, var(--ink-soft) 55%, var(--surface));
}

.sides {
  display: grid;
  gap: 0.625rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.sides li {
  display: grid;
  grid-template-columns: 2rem 1fr 1fr 2rem;
  align-items: center;
  row-gap: 0.2rem;
}

.sides__name {
  grid-column: 1 / -1;
  font-size: 0.875rem;
  font-weight: 650;
  line-height: 1.2;
  text-align: center;
}

.sides__half {
  display: flex;
  height: 1rem;
}

.sides__half span {
  height: 100%;
}

.sides__half--closed {
  justify-content: flex-end;
  border-right: 1px solid var(--ink);
}

.sides__half--open {
  border-left: 1px solid var(--ink);
}

.sides__half--closed span {
  border-radius: 0.25rem 0 0 0.25rem;
}

.sides__half--open span {
  border-radius: 0 0.25rem 0.25rem 0;
}

.sides__number {
  color: var(--ink-soft);
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
}

.sides__number--open {
  text-align: right;
}

.sizes {
  display: grid;
  gap: 0.625rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.sizes li {
  display: grid;
  grid-template-columns: minmax(0, 10.5rem) 1fr;
  align-items: center;
  gap: 0.75rem;
}

.sizes__key {
  margin-right: 0.35rem;
  white-space: nowrap;
}

.sizes__name {
  font-size: 0.875rem;
  font-weight: 650;
  line-height: 1.2;
}

.sizes__bar {
  display: flex;
  gap: 2px;
  height: 1.125rem;
}

.sizes__bar span {
  flex-basis: 0;
  border-radius: 0.25rem;
}

.sizes__small {
  background: color-mix(in srgb, var(--accent) 24%, var(--surface));
}

.sizes__medium {
  background: color-mix(in srgb, var(--accent) 62%, var(--surface));
}

.sizes__large {
  background: color-mix(in srgb, var(--accent) 65%, var(--ink));
}

.types__swatch {
  display: inline-block;
  width: 0.75rem;
  height: 0.75rem;
  border-radius: 0.2rem;
  vertical-align: -0.1rem;
}
</style>
