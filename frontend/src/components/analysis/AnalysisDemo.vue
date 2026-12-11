<script setup lang="ts">
import { computed, ref } from 'vue'
import { sheetKey, sheetsOf, type Analysis, type AnalysisTask, type Sheet } from '@/analysis'

// Zestawienia do obejrzenia: te, które się przydadzą, zostaną dopracowane, resztę się usunie.
const props = defineProps<{
  analysis: Analysis
  tasks: AnalysisTask[]
}>()

const MONTHS = ['', 'sty', 'lut', 'mar', 'kwi', 'maj', 'cze', 'lip', 'sie', 'wrz', 'paź', 'lis', 'gru']
const decimal = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 1 })

const topicName = (id: number) => props.analysis.topics.find((topic) => topic.id === id)!.name
const kindName = (code: string) =>
  props.analysis.kinds.find((kind) => kind.code === code)?.name ?? code
const sheetLabel = (sheet: { kind: string; year: number; month: number }) =>
  `${kindName(sheet.kind)} ${sheet.kind === 'maj' ? '' : MONTHS[sheet.month] + ' '}${sheet.year}`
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

// Maj i próbne liczone ze wszystkich arkuszy, niezależnie od filtra rodzaju, bo inaczej
// porównanie znika po odznaczeniu jednego z nich.
const versus = computed(() => {
  const years = new Set(props.tasks.map((task) => task.year))
  const pool = props.analysis.tasks.filter((task) => years.has(task.year))
  const average = (kind: string, topicId: number) => {
    const ofKind = pool.filter((task) => task.kind === kind)
    const sheets = sheetsOf(ofKind).length
    return sheets ? sum(ofKind.filter((task) => task.topic_id === topicId)) / sheets : 0
  }
  return props.analysis.topics
    .map((topic) => ({
      name: topic.name,
      may: average('maj', topic.id),
      trial: average('probny', topic.id),
    }))
    .filter((row) => row.may + row.trial > 0)
    .sort((a, b) => b.may - a.may)
})
const versusMax = computed(() =>
  Math.max(1, ...versus.value.flatMap((row) => [row.may, row.trial])),
)

const sheets = computed(() => sheetsOf(props.tasks))
const chosenSheet = ref('')
// Bez wyboru albo po odfiltrowaniu wybranego arkusza pokazuje najnowszy.
const sheet = computed<Sheet | undefined>(
  () => sheets.value.find((item) => item.key === chosenSheet.value) ?? sheets.value[sheets.value.length - 1],
)
const sheetChoice = computed({
  get: () => sheet.value?.key ?? '',
  set: (key: string) => (chosenSheet.value = key),
})
const structure = computed(() => {
  if (!sheet.value) return []
  const own = props.tasks.filter((task) => sheetKey(task) === sheet.value!.key)
  const total = sum(own)
  const byTopic = new Map<number, number>()
  for (const task of own) byTopic.set(task.topic_id, (byTopic.get(task.topic_id) ?? 0) + task.points)
  return [...byTopic.entries()]
    .map(([id, points]) => ({ name: topicName(id), points, share: points / total }))
    .sort((a, b) => b.points - a.points)
})
const structureMax = computed(() => Math.max(0.01, ...structure.value.map((row) => row.share)))

const top = computed(() =>
  [...props.tasks]
    .sort((a, b) => b.points - a.points || b.year - a.year || a.number - b.number)
    .slice(0, 12),
)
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
        <h3>Maj a próbne</h3>
        <p class="demo__hint">
          Średnio punktów na arkusz: maj <span class="demo__swatch demo__swatch--closed" />,
          próbne <span class="demo__swatch demo__swatch--trial" />. Wszystkie rodzaje arkuszy.
        </p>
        <ul class="demo__bars">
          <li v-for="row in versus" :key="row.name">
            <span class="demo__name">{{ row.name }}</span>
            <span class="demo__pair">
              <span
                class="demo__part demo__part--closed"
                :style="{ width: `${(row.may / versusMax) * 100}%` }"
              />
              <span
                class="demo__part demo__part--trial"
                :style="{ width: `${(row.trial / versusMax) * 100}%` }"
              />
            </span>
            <span class="demo__number">
              {{ decimal.format(row.may) }} / {{ decimal.format(row.trial) }}
            </span>
          </li>
        </ul>
      </article>

      <article class="demo__card">
        <div class="demo__head">
          <h3>Z czego składa się arkusz</h3>
          <select v-model="sheetChoice" aria-label="Arkusz">
            <option v-for="item in sheets" :key="item.key" :value="item.key">
              {{ sheetLabel(item) }}
            </option>
          </select>
        </div>
        <p class="demo__hint">Udział tematów w punktach wybranego arkusza.</p>
        <ul class="demo__bars">
          <li v-for="row in structure" :key="row.name">
            <span class="demo__name">{{ row.name }}</span>
            <span class="demo__stack">
              <span
                class="demo__part demo__part--closed"
                :style="{ width: `${(row.share / structureMax) * 100}%` }"
              />
            </span>
            <span class="demo__number">{{ Math.round(row.share * 100) }}%</span>
          </li>
        </ul>
      </article>

      <article class="demo__card">
        <h3>Zadania za najwięcej punktów</h3>
        <ol class="demo__top">
          <li v-for="task in top" :key="task.id">
            <span class="demo__points">{{ task.points }} pkt</span>
            <span>
              Zadanie {{ task.number }}{{ task.subnumber ? `.${task.subnumber}` : '' }},
              {{ sheetLabel(task) }}
              <span class="demo__topic">{{ topicName(task.topic_id) }}</span>
            </span>
          </li>
        </ol>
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

.demo__bars,
.demo__top {
  display: grid;
  gap: 0.3rem;
  padding: 0;
  list-style: none;
}

.demo__bars li {
  display: grid;
  grid-template-columns: minmax(7rem, 11rem) 1fr 4.5rem;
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

.demo__pair {
  display: grid;
  gap: 2px;
}

.demo__pair .demo__part {
  height: 0.4rem;
  border-radius: 999px;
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

.demo__part--trial,
.demo__swatch--trial {
  background: var(--map-last);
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

.demo__top li {
  display: grid;
  grid-template-columns: 3.25rem 1fr;
  gap: 0.5rem;
  font-size: 0.875rem;
}

.demo__points {
  font-weight: 750;
  font-variant-numeric: tabular-nums;
}

.demo__topic {
  display: block;
  color: var(--ink-soft);
  font-size: 0.8125rem;
}
</style>
