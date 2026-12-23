<script setup lang="ts">
import { computed } from 'vue'
import { taskColor, tenTasks, type Analysis, type AnalysisTask } from '@/analysis'

const props = defineProps<{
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

const perTask = computed(() =>
  props.analysis.topics
    .map((topic) => {
      const own = props.tasks.filter((task) => task.topic_id === topic.id)
      return {
        name: topic.name,
        tasks: own.length,
        average: own.length ? sum(own) / own.length : 0,
        ten: own.length ? tenTasks(own) : [],
      }
    })
    .filter((row) => row.tasks > 0)
    .sort((a, b) => b.average - a.average || b.tasks - a.tasks),
)
const highestPoints = computed(() => Math.max(...props.tasks.map((task) => task.points)))
const perTaskMax = computed(() => Math.max(1, ...perTask.value.map((row) => row.average)))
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
        <h3>Ile punktów za jedno zadanie</h3>
        <p class="types__hint">Średnia ze wszystkich zadań z tematu.</p>
        <ul class="types__bars">
          <li v-for="row in perTask" :key="row.name">
            <span class="types__name">{{ row.name }}</span>
            <span class="types__stack">
              <span
                class="types__part"
                :style="{ width: `${(row.average / perTaskMax) * 100}%` }"
              />
            </span>
            <span class="types__number"
              >{{ decimal.format(row.average) }} ({{ row.tasks }} zad.)</span
            >
          </li>
        </ul>
      </article>

      <article class="types__card types__card--wide">
        <h3>Dziesięć zadań z tematu</h3>
        <p class="types__hint">
          Gdyby wylosować 10 zadań z tematu, tyle punktów byłoby za każde z nich.
        </p>
        <ul class="ten">
          <li v-for="row in perTask" :key="row.name">
            <span class="ten__name">{{ row.name }}</span>
            <span class="ten__average">średnio {{ decimal.format(row.average) }} pkt</span>
            <span class="ten__tasks" role="img" :aria-label="`punkty: ${row.ten.join(', ')}`">
              <span
                v-for="(points, index) in row.ten"
                :key="index"
                class="ten__task"
                :style="taskColor(points, highestPoints)"
              >
                {{ points }}
              </span>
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

.types__bars {
  display: grid;
  gap: 0.3rem;
  padding: 0;
  list-style: none;
}

.types__bars li {
  display: grid;
  grid-template-columns: minmax(7rem, 11rem) 1fr 6.5rem;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.8125rem;
}

.types__name {
  line-height: 1.2;
}

.types__stack {
  display: flex;
  height: 0.75rem;
  border-radius: 999px;
  background: var(--track);
  overflow: hidden;
}

.types__part {
  display: block;
  height: 100%;
}

.types__part,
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

.types__card--wide {
  grid-column: 1 / -1;
}

.ten {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr));
  gap: 0.875rem 2rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.ten li {
  display: grid;
  grid-template-columns: 1fr auto;
  align-content: end;
  align-items: end;
  gap: 0.3rem 0.75rem;
}

.ten__name {
  font-size: 0.875rem;
  font-weight: 650;
  line-height: 1.2;
}

.ten__average {
  color: var(--ink-soft);
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
}

.ten__tasks {
  display: grid;
  grid-column: 1 / -1;
  grid-template-columns: repeat(10, 1fr);
  gap: 0.25rem;
}

.ten__task {
  height: 1.75rem;
  border-radius: 0.375rem;
  font-size: 0.875rem;
  font-weight: 700;
  line-height: 1.75rem;
  text-align: center;
}

.types__swatch {
  display: inline-block;
  width: 0.75rem;
  height: 0.75rem;
  border-radius: 0.2rem;
  vertical-align: -0.1rem;
}

.types__number {
  color: var(--ink-soft);
  font-variant-numeric: tabular-nums;
  text-align: right;
}
</style>
