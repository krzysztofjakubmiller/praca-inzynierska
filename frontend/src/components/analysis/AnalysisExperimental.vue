<script setup lang="ts">
import { computed, ref } from 'vue'
import { sheetsOf, type Analysis, type AnalysisTask } from '@/analysis'

const props = defineProps<{
  analysis: Analysis
  tasks: AnalysisTask[]
}>()

const decimal = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 1 })
const signed = (value: number) => `${value > 0 ? '+' : ''}${decimal.format(value)}`

const years = computed(() => [...new Set(props.tasks.map((task) => task.year))].sort())

// Średnio punktów z tematu na arkusz w każdym roku, żeby rok z większą liczbą arkuszy
// nie wyglądał na wzrost.
const series = computed(() => {
  const sheetsInYear = new Map(
    years.value.map((year) => [year, sheetsOf(props.tasks.filter((task) => task.year === year)).length]),
  )
  return props.analysis.topics
    .map((topic) => {
      const values = years.value.map((year) => {
        const points = props.tasks
          .filter((task) => task.topic_id === topic.id && task.year === year)
          .reduce((total, task) => total + task.points, 0)
        return points / sheetsInYear.get(year)!
      })
      return { id: topic.id, name: topic.name, values, change: values[values.length - 1]! - values[0]! }
    })
    .filter((row) => row.values.some((value) => value > 0))
})

const selected = ref<number | null>(null)
const select = (id: number) => (selected.value = selected.value === id ? null : id)

// Miejsca w rankingu każdego roku. Remis rozstrzyga kolejność tematów w podstawie programowej.
const ranks = computed(() =>
  years.value.map((_, index) => {
    const order = [...series.value].sort((a, b) => b.values[index]! - a.values[index]!)
    return new Map(order.map((row, rank) => [row.id, rank]))
  }),
)
const bump = computed(() => {
  const last = ranks.value.length - 1
  const rows = series.value.map((row) => ({
    ...row,
    ranks: ranks.value.map((rank) => rank.get(row.id)!),
    moved: ranks.value[0]!.get(row.id)! - ranks.value[last]!.get(row.id)!,
  }))
  const byMove = [...rows].sort((a, b) => b.moved - a.moved)
  const risers = new Set(byMove.filter((row) => row.moved > 0).slice(0, 3).map((row) => row.id))
  const fallers = new Set(
    byMove.reverse().filter((row) => row.moved < 0).slice(0, 3).map((row) => row.id),
  )
  return rows.map((row) => ({
    ...row,
    tone:
      selected.value === row.id
        ? 'on'
        : selected.value !== null
          ? 'rest'
          : risers.has(row.id)
            ? 'up'
            : fallers.has(row.id)
              ? 'down'
              : 'rest',
  }))
})
// Wyróżnione linie rysowane na końcu, żeby szare ich nie zasłaniały.
const bumpDrawOrder = computed(() =>
  [...bump.value].sort((a, b) => Number(a.tone !== 'rest') - Number(b.tone !== 'rest')),
)
const BUMP_W = 480
const BUMP_LEFT = 34
const BUMP_RIGHT = BUMP_W - 228
const BUMP_TOP = 30
const BUMP_ROW = 24
const bumpHeight = computed(() => BUMP_TOP + series.value.length * BUMP_ROW + 4)
const bumpX = (index: number) =>
  BUMP_LEFT + (years.value.length > 1 ? (index / (years.value.length - 1)) * (BUMP_RIGHT - BUMP_LEFT) : 0)
const bumpY = (rank: number) => BUMP_TOP + rank * BUMP_ROW + BUMP_ROW / 2
const bumpLine = (row: { ranks: number[] }) =>
  row.ranks.map((rank, index) => `${bumpX(index)},${bumpY(rank)}`).join(' ')

const sparks = computed(() => [...series.value].sort((a, b) => b.change - a.change))
const sparkMax = computed(() => Math.max(0.1, ...series.value.flatMap((row) => row.values)))
const sparkLine = (values: number[]) =>
  values
    .map((value, index) => `${(index / (values.length - 1)) * 100},${30 - (value / sparkMax.value) * 28}`)
    .join(' ')
const toneOf = (change: number) => (change > 0.05 ? 'up' : change < -0.05 ? 'down' : 'flat')

// Czas nauki z arkusza „Matura Tier Lista”; temat bez wpisu dostaje średnią, tak jak w rankingu.
const effort = computed(() => {
  const hours = props.analysis.params.hours
  const given = Object.values(hours)
  if (!given.length) return []
  const mean = given.reduce((total, value) => total + value, 0) / given.length
  const sheets = sheetsOf(props.tasks).length
  return props.analysis.topics
    .map((topic) => ({
      id: topic.id,
      name: topic.name,
      hours: props.analysis.params.hours[topic.code] ?? mean,
      points:
        props.tasks
          .filter((task) => task.topic_id === topic.id)
          .reduce((total, task) => total + task.points, 0) / Math.max(1, sheets),
    }))
    .filter((row) => row.points > 0)
})
const SCATTER_W = 440
const SCATTER_H = 300
const SCATTER_LEFT = 44
const SCATTER_BOTTOM = SCATTER_H - 40
const hoursMax = computed(() => Math.ceil(Math.max(1, ...effort.value.map((row) => row.hours)) + 0.25))
const pointsMax = computed(() => Math.ceil(Math.max(1, ...effort.value.map((row) => row.points)) * 1.1))
const scatterX = (hours: number) => SCATTER_LEFT + (hours / hoursMax.value) * (SCATTER_W - SCATTER_LEFT - 16)
const scatterY = (points: number) => SCATTER_BOTTOM - (points / pointsMax.value) * (SCATTER_BOTTOM - 16)
const hourTicks = computed(() => Array.from({ length: hoursMax.value + 1 }, (_, index) => index))
const pointTicks = computed(() => {
  const step = pointsMax.value > 6 ? 2 : 1
  return Array.from({ length: Math.floor(pointsMax.value / step) + 1 }, (_, index) => index * step)
})
const meanOf = (values: number[]) => values.reduce((total, value) => total + value, 0) / values.length
const meanHours = computed(() => meanOf(effort.value.map((row) => row.hours)))
const meanPoints = computed(() => meanOf(effort.value.map((row) => row.points)))
const picked = computed(
  () =>
    effort.value.find((row) => row.id === selected.value) ??
    [...effort.value].sort((a, b) => b.points / b.hours - a.points / a.hours)[0],
)
</script>

<template>
  <section class="exp" aria-labelledby="exp-title">
    <h2 id="exp-title" class="exp__title">Eksperymentalne</h2>
    <p class="exp__note">
      Te same dane pokazane inaczej niż słupkami. Stuknij temat, żeby go wyróżnić na wszystkich
      wykresach.
    </p>

    <p v-if="years.length < 2" class="exp__note">
      Do trendów potrzeba co najmniej dwóch lat w filtrze.
    </p>

    <div v-else class="exp__grid">
      <article class="exp__card exp__card--wide">
        <h3>Miejsce tematu w kolejnych latach</h3>
        <p class="exp__hint">
          Ranking tematów według średnich punktów na arkusz w danym roku. Linia w górę to temat,
          który zyskuje.
          <span class="exp__swatch exp__swatch--up" /> najwięcej zyskały,
          <span class="exp__swatch exp__swatch--down" /> najwięcej straciły.
        </p>
        <svg :viewBox="`0 0 ${BUMP_W} ${bumpHeight}`" class="exp__svg" role="img" aria-label="Ranking tematów w kolejnych latach">
          <text
            v-for="(year, index) in years"
            :key="year"
            :x="bumpX(index)"
            y="16"
            class="exp__year"
          >
            {{ year }}
          </text>
          <text
            v-for="(_, rank) in series"
            :key="rank"
            :x="BUMP_LEFT - 18"
            :y="bumpY(rank) + 5"
            class="exp__rank"
          >
            {{ rank + 1 }}
          </text>
          <g
            v-for="row in bumpDrawOrder"
            :key="row.id"
            :class="['exp__bump', `exp__bump--${row.tone}`]"
            @click="select(row.id)"
          >
            <title>{{ row.name }}</title>
            <polyline :points="bumpLine(row)" class="exp__hit" />
            <polyline :points="bumpLine(row)" class="exp__path" />
            <circle
              v-for="(rank, index) in row.ranks"
              :key="index"
              :cx="bumpX(index)"
              :cy="bumpY(rank)"
              r="4.5"
              class="exp__node"
            />
            <text :x="BUMP_RIGHT + 14" :y="bumpY(row.ranks[row.ranks.length - 1]!) + 5" class="exp__name">
              {{ row.name }}
              <tspan v-if="row.moved" class="exp__moved" dx="4">
                {{ row.moved > 0 ? '▲' : '▼' }}{{ Math.abs(row.moved) }}
              </tspan>
            </text>
          </g>
        </svg>
      </article>

      <article class="exp__card exp__card--wide">
        <h3>Trend każdego tematu</h3>
        <p class="exp__hint">
          Średnio punktów na arkusz od {{ years[0] }} do {{ years[years.length - 1] }}, wszystkie
          wykresy w tej samej skali. Od rosnących do malejących.
        </p>
        <ul class="exp__sparks">
          <li
            v-for="row in sparks"
            :key="row.id"
            :class="['exp__spark', `exp__spark--${toneOf(row.change)}`, { 'exp__spark--on': selected === row.id }]"
            @click="select(row.id)"
          >
            <span class="exp__spark-name">{{ row.name }}</span>
            <svg viewBox="0 0 100 32" preserveAspectRatio="none" class="exp__spark-svg" aria-hidden="true">
              <line x1="0" x2="100" y1="30" y2="30" class="exp__spark-base" />
              <polyline :points="sparkLine(row.values)" class="exp__spark-line" />
            </svg>
            <span class="exp__spark-change">
              {{ decimal.format(row.values[0]!) }} → {{ decimal.format(row.values[row.values.length - 1]!) }}
              <strong>{{ signed(row.change) }}</strong>
            </span>
          </li>
        </ul>
      </article>

      <article v-if="effort.length" class="exp__card exp__card--wide">
        <h3>Czas nauki a punkty</h3>
        <p class="exp__hint">
          Każda kropka to temat. W lewym górnym rogu tematy, które dają dużo punktów przy krótkiej
          nauce. Przerywane linie to średnie.
        </p>
        <svg :viewBox="`0 0 ${SCATTER_W} ${SCATTER_H}`" class="exp__svg" role="img" aria-label="Czas nauki a punkty z tematu">
          <g v-for="tick in pointTicks" :key="`y${tick}`">
            <line :x1="SCATTER_LEFT" :x2="SCATTER_W - 16" :y1="scatterY(tick)" :y2="scatterY(tick)" class="exp__grid-line" />
            <text :x="SCATTER_LEFT - 8" :y="scatterY(tick) + 5" class="exp__tick exp__tick--y">{{ tick }}</text>
          </g>
          <text v-for="tick in hourTicks" :key="`x${tick}`" :x="scatterX(tick)" :y="SCATTER_BOTTOM + 20" class="exp__tick">
            {{ tick }}
          </text>
          <text :x="SCATTER_W - 16" :y="SCATTER_H - 2" class="exp__axis-title exp__axis-title--end">godziny nauki</text>
          <text :x="SCATTER_LEFT" y="10" class="exp__axis-title">pkt na arkusz</text>
          <line :x1="scatterX(meanHours)" :x2="scatterX(meanHours)" :y1="16" :y2="SCATTER_BOTTOM" class="exp__mean" />
          <line :x1="SCATTER_LEFT" :x2="SCATTER_W - 16" :y1="scatterY(meanPoints)" :y2="scatterY(meanPoints)" class="exp__mean" />
          <text :x="SCATTER_LEFT + 6" y="32" class="exp__corner">opłaca się</text>
          <g
            v-for="row in effort"
            :key="row.id"
            :class="['exp__dot', { 'exp__dot--on': picked?.id === row.id }]"
            @click="select(row.id)"
          >
            <title>{{ row.name }}</title>
            <circle :cx="scatterX(row.hours)" :cy="scatterY(row.points)" r="14" class="exp__hit-dot" />
            <circle :cx="scatterX(row.hours)" :cy="scatterY(row.points)" r="6" class="exp__dot-mark" />
          </g>
        </svg>
        <p v-if="picked" class="exp__picked">
          <strong>{{ picked.name }}</strong>: {{ decimal.format(picked.hours) }} h nauki,
          {{ decimal.format(picked.points) }} pkt na arkusz.
        </p>
      </article>
    </div>
  </section>
</template>

<style scoped>
.exp {
  display: grid;
  gap: 0.75rem;
  margin-top: 1rem;
  padding-top: 1.5rem;
  border-top: 2px dashed var(--hairline);
}

.exp__title {
  font-size: 1.375rem;
  font-weight: 750;
}

.exp__note,
.exp__hint {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.exp__grid {
  display: grid;
  gap: 0.75rem;
}

.exp__card {
  display: grid;
  align-content: start;
  gap: 0.5rem;
  min-width: 0;
  padding: 1rem 1.125rem 1.125rem;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.exp__card h3 {
  font-size: 1.0625rem;
  font-weight: 700;
}

.exp__svg {
  width: 100%;
  max-width: 44rem;
  height: auto;
}

.exp__swatch {
  display: inline-block;
  width: 0.75rem;
  height: 0.75rem;
  border-radius: 0.2rem;
  vertical-align: -0.1rem;
}

.exp__swatch--up {
  background: var(--accent);
}

.exp__swatch--down {
  background: var(--map-last);
}

.exp__year,
.exp__tick {
  fill: var(--ink-soft);
  font-size: 14px;
  text-anchor: middle;
}

.exp__year {
  font-weight: 700;
}

.exp__rank,
.exp__tick--y {
  fill: var(--ink-soft);
  font-size: 13px;
  text-anchor: end;
}

.exp__bump {
  --line: var(--track);
  cursor: pointer;
}

.exp__bump--up,
.exp__bump--on {
  --line: var(--accent);
}

.exp__bump--down {
  --line: var(--map-last);
}

.exp__hit {
  fill: none;
  stroke: transparent;
  stroke-width: 14;
}

.exp__path {
  fill: none;
  stroke: var(--line);
  stroke-width: 2;
  stroke-linejoin: round;
}

.exp__bump--up .exp__path,
.exp__bump--down .exp__path,
.exp__bump--on .exp__path {
  stroke-width: 3.5;
}

.exp__node {
  fill: var(--line);
  stroke: var(--surface);
  stroke-width: 2;
}

.exp__name {
  fill: var(--ink-soft);
  font-size: 14px;
}

.exp__bump--up .exp__name,
.exp__bump--down .exp__name,
.exp__bump--on .exp__name {
  fill: var(--ink);
  font-weight: 700;
}

.exp__moved {
  font-size: 12px;
  font-weight: 600;
}

.exp__sparks {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(8.5rem, 1fr));
  gap: 0.5rem;
  padding: 0;
  list-style: none;
}

.exp__spark {
  --line: var(--ink-soft);
  display: grid;
  gap: 0.25rem;
  min-width: 0;
  padding: 0.5rem 0.625rem;
  border: 1.5px solid var(--hairline);
  border-radius: 0.625rem;
  cursor: pointer;
}

.exp__spark--up {
  --line: var(--accent);
}

.exp__spark--down {
  --line: var(--map-last);
}

.exp__spark--on {
  border-color: var(--ink);
}

.exp__spark-name {
  font-size: 0.8125rem;
  font-weight: 600;
  line-height: 1.25;
  hyphens: auto;
  overflow-wrap: anywhere;
}

.exp__spark-svg {
  width: 100%;
  height: 2.25rem;
  overflow: visible;
}

.exp__spark-base {
  stroke: var(--hairline);
  vector-effect: non-scaling-stroke;
}

.exp__spark-line {
  fill: none;
  stroke: var(--line);
  stroke-width: 2.5;
  stroke-linejoin: round;
  vector-effect: non-scaling-stroke;
}

.exp__spark-change {
  color: var(--ink-soft);
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
}

.exp__spark-change strong {
  float: right;
  color: var(--ink);
}

.exp__grid-line {
  stroke: var(--hairline);
}

.exp__axis-title {
  fill: var(--ink-soft);
  font-size: 13px;
}

.exp__axis-title--end {
  text-anchor: end;
}

.exp__mean {
  stroke: var(--ink-soft);
  stroke-dasharray: 4 4;
  opacity: 0.6;
}

.exp__corner {
  fill: var(--accent);
  font-size: 13px;
  font-weight: 700;
}

.exp__dot {
  cursor: pointer;
}

.exp__hit-dot {
  fill: transparent;
}

.exp__dot-mark {
  fill: color-mix(in srgb, var(--accent) 55%, var(--surface));
  stroke: var(--surface);
  stroke-width: 2;
}

.exp__dot--on .exp__dot-mark {
  fill: var(--map-last);
  r: 8;
}

.exp__picked {
  font-size: 0.875rem;
}
</style>
