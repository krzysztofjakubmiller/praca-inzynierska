<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  compareLatest,
  pointsPerSheet,
  sheetsOf,
  type Analysis,
  type AnalysisTask,
  type Sheet,
} from '@/analysis'

const props = defineProps<{
  analysis: Analysis
  tasks: AnalysisTask[]
}>()

// Od grudnia 2024 arkusze są układane według obecnych wymagań, więc tu przebiega granica między
// starymi a nowymi.
const NEW_FROM = 202412
// Trochę mniej niż 1, żeby zmiana z 1,98 na 1,00 liczyła się jako cały punkt.
const FULL_POINT = 0.95
const LIST_LENGTH = 10
const MONTHS = [
  '',
  'sty',
  'lut',
  'mar',
  'kwi',
  'maj',
  'cze',
  'lip',
  'sie',
  'wrz',
  'paź',
  'lis',
  'gru',
]
const TOP = 5
const TOP_YEARS = 5
const ROW = 44

const decimal = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 1 })
const signed = (value: number) => `${value > 0 ? '+' : ''}${decimal.format(value)}`
const pointsWord = new Intl.PluralRules('pl-PL')
const POINT_FORMS: Record<string, string> = { one: 'punkt', few: 'punkty', many: 'punktów' }
const pointsText = (value: number) => `${value} ${POINT_FORMS[pointsWord.select(value)]}`

// Lista sławy bierze zawsze wszystkie lata, niezależnie od filtrów strony.
const fameKind = ref(
  props.analysis.tasks.some((task) => task.kind === 'maj') ? 'maj' : props.analysis.tasks[0]!.kind,
)
const fame = computed(() => compareLatest(props.analysis, fameKind.value))
const showAll = ref(false)
const kindName = (code: string) => props.analysis.kinds.find((kind) => kind.code === code)!.name
const sheetLabel = (sheet: Sheet) =>
  `${kindName(sheet.kind).toLowerCase()} ${sheet.kind === 'probny' ? `${MONTHS[sheet.month]} ` : ''}${sheet.year}`

// Własny wybór rodzajów arkuszy, niezależny od filtra na górze strony; lata zostają z góry.
const kinds = ref(new Set(['maj', 'probny']))
const pool = computed(() => {
  const chosenYears = new Set(props.tasks.map((task) => task.year))
  return props.analysis.tasks.filter(
    (task) => chosenYears.has(task.year) && kinds.value.has(task.kind),
  )
})
const kindsInData = computed(() =>
  props.analysis.kinds.filter((kind) =>
    props.analysis.tasks.some((task) => task.kind === kind.code),
  ),
)
function toggleKind(code: string) {
  const next = new Set(kinds.value)
  if (!next.delete(code)) next.add(code)
  kinds.value = next
}

const fullPoints = computed(() => props.analysis.params.full_points)
const years = computed(() => [...new Set(pool.value.map((task) => task.year))].sort())
const topics = computed(() => {
  const byYear = years.value.map((year) => pool.value.filter((task) => task.year === year))
  const rows = props.analysis.topics
    .map((topic) => {
      const points = byYear.map((tasks) => pointsPerSheet(tasks, topic.id, fullPoints.value))
      return {
        id: topic.id,
        name: topic.name,
        points,
        change: points[points.length - 1]! - points[0]!,
      }
    })
    .filter((row) => row.points.some((value) => value > 0))
  // Remis rozstrzyga kolejność tematów w podstawie programowej.
  const orders = years.value.map((_, index) =>
    [...rows].sort((a, b) => b.points[index]! - a.points[index]!).map((row) => row.id),
  )
  return rows.map((row) => ({ ...row, places: orders.map((order) => order.indexOf(row.id) + 1) }))
})

const topYears = computed(() => years.value.slice(-TOP_YEARS))
const topX = (index: number) => (index / (topYears.value.length - 1)) * 100
const topTopics = computed(() =>
  [...topics.value]
    .sort((a, b) => a.places[a.places.length - 1]! - b.places[b.places.length - 1]!)
    .slice(0, TOP)
    .map((row, index) => ({
      id: row.id,
      name: row.name,
      color: `var(--line-${index + 1})`,
      dots: row.places.slice(-TOP_YEARS).map((place, year) => ({
        x: topX(year),
        // Miejsca spoza piątki trafiają do jednego rzędu, lekko rozsunięte, żeby się nie zakrywały.
        y: place > TOP ? (TOP + 0.5) * ROW + (index - 2) * 4 : (place - 0.5) * ROW,
      })),
    })),
)

const sparks = computed(() => [...topics.value].sort((a, b) => b.change - a.change))
const sparkMax = computed(() => Math.max(0.1, ...topics.value.flatMap((row) => row.points)))
const sparkLine = (points: number[]) =>
  points
    .map(
      (value, index) =>
        `${(index / (points.length - 1)) * 100},${30 - (value / sparkMax.value) * 28}`,
    )
    .join(' ')
const toneOf = (change: number) => (change > 0.05 ? 'up' : change < -0.05 ? 'down' : 'flat')

const isNew = (task: AnalysisTask) => task.year * 100 + task.month >= NEW_FROM
const oldTasks = computed(() => pool.value.filter((task) => !isNew(task)))
const newTasks = computed(() => pool.value.filter(isNew))
const differences = computed(() =>
  topics.value
    .map((row) => ({
      id: row.id,
      name: row.name,
      change:
        pointsPerSheet(newTasks.value, row.id, fullPoints.value) -
        pointsPerSheet(oldTasks.value, row.id, fullPoints.value),
    }))
    .filter((row) => Math.abs(row.change) >= FULL_POINT)
    .map((row) => ({ ...row, change: Math.round(row.change) }))
    .sort((a, b) => b.change - a.change),
)
</script>

<template>
  <section class="changes" aria-labelledby="changes-title">
    <h2 id="changes-title" class="changes__title">Jak zmieniają się tematy</h2>

    <article class="changes__card">
      <h3>Lista sławy</h3>
      <div class="changes__kinds">
        <button
          v-for="kind in kindsInData"
          :key="kind.code"
          type="button"
          class="changes__chip"
          :aria-pressed="kind.code === fameKind"
          @click="fameKind = kind.code"
        >
          {{ kind.name }}
        </button>
      </div>
      <p class="changes__hint">
        Najnowszy arkusz, {{ sheetLabel(fame.latest)
        }}<template v-if="fame.past.length"
          >, na tle wcześniejszych: {{ fame.past.map(sheetLabel).join(', ') }}. Strzałka pokazuje, o
          ile miejsc temat się przesunął.</template
        ><template v-else
          >. Nie ma jeszcze wcześniejszych arkuszy, z którymi można go porównać.</template
        >
      </p>
      <ol class="places">
        <li v-for="row in fame.topics.slice(0, showAll ? undefined : LIST_LENGTH)" :key="row.id">
          <span class="places__number">{{ row.place }}</span>
          <span class="places__name">
            {{ row.name }}
            <small>
              {{ decimal.format(row.now) }} pkt<template v-if="fame.past.length"
                >, wcześniej średnio {{ decimal.format(row.before) }} pkt</template
              >
            </small>
          </span>
          <template v-if="fame.past.length">
            <span v-if="!row.before" class="places__up">nowość</span>
            <span
              v-else-if="row.moved > 0"
              class="places__up"
              role="img"
              :aria-label="`w górę o ${row.moved}`"
            >
              ▲ {{ row.moved }}
            </span>
            <span
              v-else-if="row.moved < 0"
              class="places__down"
              role="img"
              :aria-label="`w dół o ${-row.moved}`"
            >
              ▼ {{ -row.moved }}
            </span>
            <span v-else class="places__same">bez zmian</span>
          </template>
        </li>
      </ol>
      <button
        v-if="fame.topics.length > LIST_LENGTH"
        type="button"
        class="changes__more"
        @click="showAll = !showAll"
      >
        {{ showAll ? 'Pokaż mniej' : `Pokaż wszystkie (${fame.topics.length})` }}
      </button>
    </article>

    <div class="changes__kinds">
      <span class="changes__label">Arkusze</span>
      <button
        v-for="kind in kindsInData"
        :key="kind.code"
        type="button"
        class="changes__chip"
        :aria-pressed="kinds.has(kind.code)"
        @click="toggleKind(kind.code)"
      >
        {{ kind.name }}
      </button>
    </div>

    <p v-if="years.length < 2" class="changes__hint">
      Do porównania potrzeba co najmniej dwóch lat z wybranymi arkuszami.
    </p>

    <template v-else>
      <article class="changes__card">
        <h3>Pierwsza piątka</h3>
        <p class="changes__hint">
          Pięć tematów, które teraz są najwyżej, i miejsca, które miały wcześniej.
        </p>
        <div class="top">
          <div class="top__years">
            <span
              v-for="(year, index) in topYears"
              :key="year"
              :style="{ left: `${topX(index)}%` }"
            >
              {{ year }}
            </span>
          </div>
          <div class="top__chart" :style="{ height: `${(TOP + 1) * ROW}px` }">
            <svg
              :viewBox="`0 0 100 ${(TOP + 1) * ROW}`"
              preserveAspectRatio="none"
              aria-hidden="true"
            >
              <polyline
                v-for="row in topTopics"
                :key="row.id"
                :points="row.dots.map((dot) => `${dot.x},${dot.y}`).join(' ')"
                :stroke="row.color"
              />
            </svg>
            <template v-for="row in topTopics" :key="row.id">
              <span
                v-for="(dot, index) in row.dots"
                :key="index"
                class="top__dot"
                :style="{ left: `${dot.x}%`, top: `${dot.y}px`, background: row.color }"
              />
            </template>
          </div>
          <ol class="top__names">
            <li v-for="(row, index) in topTopics" :key="row.id" :style="{ height: `${ROW}px` }">
              {{ index + 1 }}. {{ row.name }}
            </li>
            <li class="top__lower" :style="{ height: `${ROW}px` }">niżej niż {{ TOP }}. miejsce</li>
          </ol>
        </div>
      </article>

      <article class="changes__card">
        <h3>Trend każdego tematu</h3>
        <p class="changes__hint">
          Punkty z tematu w całym arkuszu od {{ years[0] }} do {{ years[years.length - 1] }}. Od
          rosnących do malejących.
        </p>
        <ul class="sparks">
          <li
            v-for="row in sparks"
            :key="row.id"
            :class="['spark', `spark--${toneOf(row.change)}`]"
          >
            <span class="spark__name">{{ row.name }}</span>
            <svg
              viewBox="0 0 100 32"
              preserveAspectRatio="none"
              class="spark__chart"
              aria-hidden="true"
            >
              <line x1="0" x2="100" y1="30" y2="30" class="spark__base" />
              <polyline :points="sparkLine(row.points)" class="spark__line" />
            </svg>
            <span class="spark__change">
              {{ decimal.format(row.points[0]!) }} →
              {{ decimal.format(row.points[row.points.length - 1]!) }}
              <strong>{{ signed(row.change) }}</strong>
            </span>
          </li>
        </ul>
      </article>

      <article class="changes__card">
        <h3>Przybyło i ubyło</h3>
        <p v-if="!oldTasks.length || !newTasks.length" class="changes__hint">
          Do porównania potrzeba arkuszy sprzed grudnia 2024 i nowszych.
        </p>
        <template v-else>
          <p class="changes__hint">
            Nowe arkusze ({{ sheetsOf(newTasks).length }}, od grudnia 2024) i starsze ({{
              sheetsOf(oldTasks).length
            }}). Plus to punkt więcej niż dawniej, minus to punkt mniej.
          </p>
          <ul class="differences">
            <li v-for="row in differences" :key="row.id">
              <span class="differences__name">{{ row.name }}</span>
              <span
                :class="['differences__signs', row.change > 0 ? 'differences__signs--more' : '']"
                role="img"
                :aria-label="`${pointsText(Math.abs(row.change))} ${row.change > 0 ? 'więcej' : 'mniej'}`"
              >
                <span v-for="sign in Math.abs(row.change)" :key="sign">
                  {{ row.change > 0 ? '+' : '−' }}
                </span>
              </span>
            </li>
          </ul>
          <p class="changes__hint">
            {{ differences.length ? 'Pozostałe tematy' : 'Wszystkie tematy' }} zmieniły się o mniej
            niż 1 punkt. To opis arkuszy, które już były, a nie przepowiednia następnego.
          </p>
        </template>
      </article>
    </template>
  </section>
</template>

<style scoped>
.changes {
  display: grid;
  gap: 0.75rem;
  margin-top: 1rem;
  padding-top: 1.5rem;
  border-top: 2px dashed var(--hairline);
}

.changes__title {
  font-size: 1.375rem;
  font-weight: 750;
}

.changes__hint,
.changes__label {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.changes__label {
  margin-right: 0.25rem;
}

.changes__kinds {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
}

.changes__chip,
.changes__more {
  min-height: 2.75rem;
  padding: 0 0.9rem;
  border: 1.5px solid var(--hairline);
  border-radius: 999px;
  background: none;
  color: var(--ink);
  font: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.changes__chip[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--surface);
}

.changes__more {
  justify-self: start;
}

.changes__card {
  display: grid;
  align-content: start;
  gap: 0.75rem;
  min-width: 0;
  padding: 1rem 1.125rem 1.125rem;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.changes__card h3 {
  font-size: 1.0625rem;
  font-weight: 700;
}

.places,
.top__names,
.sparks,
.differences {
  margin: 0;
  padding: 0;
  list-style: none;
}

.places,
.differences {
  max-width: 34rem;
}

.places li {
  display: grid;
  grid-template-columns: 2rem minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.625rem;
  padding: 0.5rem 0;
  border-bottom: 1px solid var(--hairline);
}

.places li:last-child {
  border-bottom: 0;
}

.places__number {
  font-size: 1.375rem;
  font-weight: 800;
  text-align: center;
}

.places__name {
  font-weight: 650;
  line-height: 1.25;
}

.places__name small {
  display: block;
  color: var(--ink-soft);
  font-size: 0.8125rem;
  font-weight: 400;
}

.places__up,
.places__down {
  font-weight: 750;
  white-space: nowrap;
}

.places__up {
  color: var(--correct);
}

.places__down {
  color: var(--danger);
}

.places__same {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.top {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 9rem);
  column-gap: 1.25rem;
  max-width: 40rem;
}

.top__years,
.top__chart {
  position: relative;
  margin-inline: 1rem 0;
}

.top__years {
  grid-column: 1;
  height: 1.5rem;
}

.top__years span {
  position: absolute;
  color: var(--ink-soft);
  font-size: 0.75rem;
  font-weight: 700;
  transform: translateX(-50%);
}

.top__chart {
  grid-column: 1;
}

.top__chart svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.top__chart polyline {
  fill: none;
  stroke-width: 4;
  stroke-linejoin: round;
  vector-effect: non-scaling-stroke;
}

.top__dot {
  position: absolute;
  width: 0.875rem;
  height: 0.875rem;
  border: 2px solid var(--surface);
  border-radius: 50%;
  transform: translate(-50%, -50%);
}

.top__names li {
  display: flex;
  align-items: center;
  font-size: 0.875rem;
  font-weight: 650;
  line-height: 1.15;
}

.top__names .top__lower {
  color: var(--ink-soft);
  font-weight: 400;
}

.sparks {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(8.5rem, 1fr));
  gap: 0.5rem;
}

.spark {
  --line: var(--ink-soft);
  display: grid;
  gap: 0.25rem;
  min-width: 0;
  padding: 0.5rem;
  border: 1.5px solid var(--hairline);
  border-radius: 0.625rem;
}

.spark--up {
  --line: var(--correct);
}

.spark--down {
  --line: var(--danger);
}

.spark__name {
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1.25;
  hyphens: auto;
  overflow-wrap: anywhere;
}

.spark__chart {
  width: 100%;
  height: 2.25rem;
  overflow: visible;
}

.spark__base {
  stroke: var(--hairline);
  vector-effect: non-scaling-stroke;
}

.spark__line {
  fill: none;
  stroke: var(--line);
  stroke-width: 2.5;
  stroke-linejoin: round;
  vector-effect: non-scaling-stroke;
}

.spark__change {
  color: var(--ink-soft);
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
}

.spark__change strong {
  float: right;
  color: var(--ink);
}

.differences li {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.75rem;
  padding: 0.375rem 0;
}

.differences__name {
  font-weight: 650;
  line-height: 1.25;
}

.differences__signs {
  display: flex;
  gap: 0.25rem;
}

.differences__signs span {
  display: grid;
  place-items: center;
  width: 1.625rem;
  height: 1.625rem;
  border-radius: 0.375rem;
  background: var(--danger);
  color: var(--surface);
  font-weight: 800;
}

.differences__signs--more span {
  background: var(--correct);
}
</style>
