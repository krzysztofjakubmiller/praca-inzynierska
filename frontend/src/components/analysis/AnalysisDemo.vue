<script setup lang="ts">
import { computed, ref } from 'vue'
import { sheetsOf, type Analysis, type AnalysisTask } from '@/analysis'

// Zestawienia do obejrzenia: te, które się przydadzą, zostaną dopracowane, resztę się usunie.
const props = defineProps<{
  analysis: Analysis
  tasks: AnalysisTask[]
}>()

const decimal = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 1 })

const sum = (tasks: AnalysisTask[]) => tasks.reduce((total, task) => total + task.points, 0)

// Trend: średnio punktów z tematu na arkusz w kolejnych latach, żeby rok z większą liczbą
// arkuszy nie wyglądał na wzrost.
const trendTopic = ref(props.analysis.topics[0]!.id)
const trend = computed(() => {
  const years = [...new Set(props.tasks.map((task) => task.year))].sort()
  return years.map((year) => {
    const ofYear = props.tasks.filter((task) => task.year === year)
    const sheets = sheetsOf(ofYear).length
    const points = sum(ofYear.filter((task) => task.topic_id === trendTopic.value))
    return { year, value: points / sheets }
  })
})
const trendMax = computed(() => Math.max(1, ...trend.value.map((point) => point.value)))
const TREND_W = 560
const TREND_H = 180
const trendX = (index: number) =>
  40 + (trend.value.length > 1 ? (index / (trend.value.length - 1)) * (TREND_W - 60) : 0)
const trendY = (value: number) => TREND_H - 30 - (value / trendMax.value) * (TREND_H - 50)
const trendLine = computed(() =>
  trend.value.map((point, index) => `${trendX(index)},${trendY(point.value)}`).join(' '),
)

const formats = computed(() =>
  props.analysis.topics
    .map((topic) => {
      const own = props.tasks.filter((task) => task.topic_id === topic.id)
      return {
        name: topic.name,
        closed: sum(own.filter((task) => task.closed)),
        open: sum(own.filter((task) => !task.closed)),
      }
    })
    .filter((row) => row.closed + row.open > 0)
    .sort((a, b) => b.closed + b.open - (a.closed + a.open)),
)
const formatsMax = computed(() => Math.max(1, ...formats.value.map((row) => row.closed + row.open)))

const perTask = computed(() =>
  props.analysis.topics
    .map((topic) => {
      const own = props.tasks.filter((task) => task.topic_id === topic.id)
      return { name: topic.name, tasks: own.length, average: own.length ? sum(own) / own.length : 0 }
    })
    .filter((row) => row.tasks > 0)
    .sort((a, b) => b.average - a.average || b.tasks - a.tasks),
)
const perTaskMax = computed(() => Math.max(1, ...perTask.value.map((row) => row.average)))
</script>

<template>
  <section class="demo" aria-labelledby="demo-title">
    <h2 id="demo-title" class="demo__title">Zestawienia próbne</h2>
    <p class="demo__note">Do obejrzenia: przydatne zostaną dopracowane, reszta zniknie.</p>

    <div class="demo__grid">
      <article class="demo__card demo__card--wide">
        <div class="demo__head">
          <h3>Trend tematu w kolejnych latach</h3>
          <select v-model="trendTopic" aria-label="Temat">
            <option v-for="topic in analysis.topics" :key="topic.id" :value="topic.id">
              {{ topic.name }}
            </option>
          </select>
        </div>
        <p class="demo__hint">Średnio punktów z tematu na jeden arkusz danego roku.</p>
        <svg :viewBox="`0 0 ${TREND_W} ${TREND_H}`" class="demo__trend">
          <line :x1="30" :x2="TREND_W - 10" :y1="TREND_H - 30" :y2="TREND_H - 30" class="demo__axis" />
          <polyline :points="trendLine" class="demo__line" />
          <g v-for="(point, index) in trend" :key="point.year">
            <circle :cx="trendX(index)" :cy="trendY(point.value)" r="5" class="demo__dot" />
            <text :x="trendX(index)" :y="trendY(point.value) - 10" class="demo__value">
              {{ decimal.format(point.value) }}
            </text>
            <text :x="trendX(index)" :y="TREND_H - 10" class="demo__label">{{ point.year }}</text>
          </g>
        </svg>
      </article>

      <article class="demo__card">
        <h3>Zamknięte i otwarte w temacie</h3>
        <p class="demo__hint">
          Punkty z zadań zamkniętych
          <span class="demo__swatch demo__swatch--closed" /> i otwartych
          <span class="demo__swatch demo__swatch--open" />.
        </p>
        <ul class="demo__bars">
          <li v-for="row in formats" :key="row.name">
            <span class="demo__name">{{ row.name }}</span>
            <span class="demo__stack">
              <span
                class="demo__part demo__part--closed"
                :style="{ width: `${(row.closed / formatsMax) * 100}%` }"
              />
              <span
                class="demo__part demo__part--open"
                :style="{ width: `${(row.open / formatsMax) * 100}%` }"
              />
            </span>
            <span class="demo__number">{{ row.closed }} / {{ row.open }}</span>
          </li>
        </ul>
      </article>

      <article class="demo__card">
        <h3>Średnio punktów za zadanie w temacie</h3>
        <p class="demo__hint">Ile przeciętnie jest warte jedno zadanie z tematu.</p>
        <ul class="demo__bars">
          <li v-for="row in perTask" :key="row.name">
            <span class="demo__name">{{ row.name }}</span>
            <span class="demo__stack">
              <span
                class="demo__part demo__part--closed"
                :style="{ width: `${(row.average / perTaskMax) * 100}%` }"
              />
            </span>
            <span class="demo__number">{{ decimal.format(row.average) }} ({{ row.tasks }} zad.)</span>
          </li>
        </ul>
      </article>
    </div>
  </section>
</template>

<style scoped>
.demo {
  display: grid;
  gap: 0.75rem;
  margin-top: 1rem;
  padding-top: 1.5rem;
  border-top: 2px dashed var(--hairline);
}

.demo__title {
  font-size: 1.375rem;
  font-weight: 750;
}

.demo__note,
.demo__hint {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.demo__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 26rem), 1fr));
  gap: 0.75rem;
}

.demo__card {
  display: grid;
  align-content: start;
  gap: 0.5rem;
  min-width: 0;
  padding: 1rem 1.125rem 1.125rem;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.demo__card--wide {
  grid-column: 1 / -1;
}

.demo__card h3 {
  font-size: 1.0625rem;
  font-weight: 700;
}

.demo__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.demo__head select {
  min-height: 2.25rem;
  padding: 0 0.5rem;
  border: 1.5px solid var(--hairline);
  border-radius: 0.5rem;
  background: var(--surface);
  color: var(--ink);
  font: inherit;
  font-size: 0.875rem;
}

.demo__trend {
  width: 100%;
  height: auto;
}

.demo__axis {
  stroke: var(--hairline);
}

.demo__line {
  fill: none;
  stroke: var(--accent);
  stroke-width: 3;
  stroke-linejoin: round;
}

.demo__dot {
  fill: var(--surface);
  stroke: var(--accent);
  stroke-width: 3;
}

.demo__value,
.demo__label {
  font-size: 12px;
  text-anchor: middle;
}

.demo__value {
  fill: var(--ink);
  font-weight: 700;
}

.demo__label {
  fill: var(--ink-soft);
}

.demo__bars {
  display: grid;
  gap: 0.3rem;
  padding: 0;
  list-style: none;
}

.demo__bars li {
  display: grid;
  grid-template-columns: minmax(7rem, 11rem) 1fr 6.5rem;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.8125rem;
}

.demo__name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.demo__stack {
  display: flex;
  height: 0.75rem;
  border-radius: 999px;
  background: var(--track);
  overflow: hidden;
}

.demo__part {
  display: block;
  height: 100%;
}

.demo__part--closed,
.demo__swatch--closed {
  background: var(--accent);
}

.demo__part--open,
.demo__swatch--open {
  background: color-mix(in srgb, var(--accent) 40%, var(--track));
}

.demo__swatch {
  display: inline-block;
  width: 0.75rem;
  height: 0.75rem;
  border-radius: 0.2rem;
  vertical-align: -0.1rem;
}

.demo__number {
  color: var(--ink-soft);
  font-variant-numeric: tabular-nums;
  text-align: right;
}
</style>
