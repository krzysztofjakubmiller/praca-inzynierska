<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import TaskTypes from '@/components/analysis/TaskTypes.vue'
import TopicChanges from '@/components/analysis/TopicChanges.vue'
import TopicMap from '@/components/analysis/TopicMap.vue'
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import {
  loadAnalysis,
  rankTopics,
  sheetKey,
  sheetsOf,
  type Analysis,
  type Sheet,
} from '@/analysis'
import { EXAMS, type Exam } from '@/config/exams'
import { PRODUCT_NAME } from '@/config/product'
import { myExams, profile } from '@/profile'
import { setTheme, theme } from '@/theme'

const props = defineProps<{ exam: Exam['id'] }>()

// Tak jak w arkuszu, z którego pochodzi wzór: liczą się matury majowe i próbne.
const DEFAULT_KINDS = ['maj', 'probny']
const MONTHS = ['', 'sty', 'lut', 'mar', 'kwi', 'maj', 'cze', 'lip', 'sie', 'wrz', 'paź', 'lis', 'gru']

const exams = computed(() => (profile.value ? myExams.value : EXAMS))
const analysis = ref<Analysis | null>(null)
const failed = ref(false)
const kinds = ref(new Set<string>())
const years = ref(new Set<number>())
const olderWeight = ref(0.5)

watch(
  () => props.exam,
  async (exam) => {
    analysis.value = null
    failed.value = false
    try {
      const loaded = await loadAnalysis(exam)
      if (exam !== props.exam) return
      const present = new Set(loaded.tasks.map((task) => task.kind))
      kinds.value = new Set(DEFAULT_KINDS.filter((kind) => present.has(kind)))
      years.value = new Set(loaded.tasks.map((task) => task.year))
      olderWeight.value = loaded.params.older_weight
      analysis.value = loaded
    } catch {
      if (exam === props.exam) failed.value = true
    }
  },
  { immediate: true },
)

const kindsInData = computed(() =>
  (analysis.value?.kinds ?? []).filter((kind) =>
    analysis.value!.tasks.some((task) => task.kind === kind.code),
  ),
)
const yearsInData = computed(() =>
  [...new Set((analysis.value?.tasks ?? []).map((task) => task.year))].sort(),
)
const olderYears = computed(() =>
  yearsInData.value.filter((year) => year < analysis.value!.params.full_weight_from),
)
const kindName = (code: string) => kindsInData.value.find((kind) => kind.code === code)?.name ?? code

const unchecked = computed(
  () => analysis.value?.tasks.filter((task) => !task.checked).length ?? 0,
)
const tasks = computed(() =>
  (analysis.value?.tasks ?? []).filter(
    (task) => kinds.value.has(task.kind) && years.value.has(task.year),
  ),
)
const ranking = computed(() =>
  analysis.value ? rankTopics(analysis.value, tasks.value, olderWeight.value) : [],
)
// Przy zerowej wadze i samych starszych latach żaden temat nie ma punktów, stąd 1 zamiast zera.
const topShare = computed(() => ranking.value[0]?.share || 1)
const sheets = computed(() => sheetsOf(tasks.value))
const points = computed(() => tasks.value.reduce((sum, task) => sum + task.points, 0))

const pointsAt = computed(() => {
  const sums = new Map<string, number>()
  for (const task of tasks.value) {
    const key = `${task.topic_id}/${sheetKey(task)}`
    sums.set(key, (sums.get(key) ?? 0) + task.points)
  }
  return sums
})
const hottest = computed(() => Math.max(1, ...pointsAt.value.values()))

function heat(topicId: number, sheet: Sheet) {
  const points = pointsAt.value.get(`${topicId}/${sheet.key}`) ?? 0
  return { points, share: points / hottest.value }
}

// Termin dodatkowy i poprawkowy nazywa się tak samo także wtedy, gdy odbył się w innym miesiącu.
const TERMS: Record<string, string> = { czerwiec: 'cze', sierpien: 'sie' }

function sheetLabel(sheet: Sheet) {
  if (sheet.kind === 'maj') return String(sheet.year)
  return `${TERMS[sheet.kind] ?? MONTHS[sheet.month]} ${sheet.year}`
}

const decimal = new Intl.NumberFormat('pl-PL', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
const percent = new Intl.NumberFormat('pl-PL', {
  style: 'percent',
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})

function toggle<T>(set: Set<T>, value: T) {
  const next = new Set(set)
  if (!next.delete(value)) next.add(value)
  return next
}
</script>

<template>
  <div class="analysis" :style="{ '--accent': `var(--exam-${exam})` }">
    <header class="analysis__top">
      <RouterLink class="analysis__home" :to="{ name: 'landing' }">{{ PRODUCT_NAME }}</RouterLink>
      <button
        type="button"
        class="icon-button analysis__theme"
        aria-label="Ciemny motyw"
        :aria-pressed="theme === 'dark'"
        @click="setTheme(theme === 'dark' ? 'light' : 'dark')"
      >
        <AppIcon name="theme" />
      </button>
    </header>

    <main class="analysis__main">
      <div class="analysis__intro">
        <h1 class="analysis__title">Analiza arkuszy</h1>
        <p class="analysis__lead">
          Które tematy najbardziej opłaca się powtórzyć: punkty z arkuszy CKE<template
            v-if="olderYears.length"
            >, nowsze lata liczone mocniej</template
          >.
        </p>
      </div>

      <nav class="analysis__exams" aria-label="Egzamin">
        <RouterLink
          v-for="item in exams"
          :key="item.id"
          class="analysis__exam"
          :to="{ name: 'analysis', params: { exam: item.id } }"
          :style="{ '--marker-fill': `var(--exam-${item.id})` }"
        >
          <StationMarker :shape="item.solid" class="analysis__marker" />
          {{ item.name }}
        </RouterLink>
      </nav>

      <p v-if="failed" class="analysis__message">Nie udało się wczytać danych. Odśwież stronę.</p>
      <p v-else-if="!analysis" class="analysis__message">Wczytywanie…</p>
      <p v-else-if="!analysis.tasks.length" class="analysis__message">Brak zadań tego egzaminu.</p>

      <template v-else>
        <p v-if="unchecked" class="analysis__unchecked">
          {{ unchecked }} z {{ analysis.tasks.length }} zadań nie jest jeszcze sprawdzonych, więc
          tematy części zadań mogą się zmienić.
        </p>
        <section class="analysis__filters" aria-label="Filtry">
          <div class="analysis__filter">
            <span class="analysis__filter-name">Arkusze</span>
            <button
              v-for="kind in kindsInData"
              :key="kind.code"
              type="button"
              class="analysis__chip"
              :aria-pressed="kinds.has(kind.code)"
              @click="kinds = toggle(kinds, kind.code)"
            >
              {{ kind.name }}
            </button>
          </div>
          <div class="analysis__filter">
            <span class="analysis__filter-name">Lata</span>
            <button
              v-for="year in yearsInData"
              :key="year"
              type="button"
              class="analysis__chip"
              :aria-pressed="years.has(year)"
              @click="years = toggle(years, year)"
            >
              {{ year }}
            </button>
          </div>
          <div v-if="olderYears.length" class="analysis__filter">
            <span class="analysis__filter-name">Waga</span>
            <label class="analysis__weight">
              <span>Arkusze {{ olderYears.join(' i ') }}</span>
              <input v-model.number="olderWeight" type="range" min="0" max="1" step="0.1" />
              <output>{{ decimal.format(olderWeight) }}</output>
            </label>
            <span class="analysis__weight-note">nowsze liczą się w pełni</span>
          </div>
        </section>

        <p v-if="!tasks.length" class="analysis__message">
          Wybierz co najmniej jeden rodzaj arkusza i rok.
        </p>

        <template v-else>
          <dl class="analysis__tiles">
            <div class="analysis__tile">
              <dt>Zadań</dt>
              <dd>{{ tasks.length }}</dd>
            </div>
            <div class="analysis__tile">
              <dt>Punktów</dt>
              <dd>{{ points }}</dd>
            </div>
            <div class="analysis__tile">
              <dt>Arkuszy</dt>
              <dd>{{ sheets.length }}</dd>
            </div>
            <div class="analysis__tile analysis__tile--best">
              <dt>Najbardziej opłacalny</dt>
              <dd>{{ ranking[0]!.name }}</dd>
            </div>
          </dl>

          <section class="analysis__card" aria-labelledby="ranking-title">
            <h2 id="ranking-title" class="analysis__card-title">Ranking tematów</h2>
            <p class="analysis__card-note">
              Jaki procent punktów z wybranych arkuszy daje każdy temat<template
                v-if="olderYears.length"
                >, nowsze lata liczone mocniej</template
              >.
            </p>
            <ol class="ranking">
              <li v-for="(topic, index) in ranking" :key="topic.id" class="ranking__row">
                <span class="ranking__place">{{ index + 1 }}</span>
                <span class="ranking__name">{{ topic.name }}</span>
                <span class="ranking__bar" aria-hidden="true">
                  <span
                    class="ranking__fill"
                    :style="{ transform: `translateX(${(topic.share / topShare) * 100 - 100}%)` }"
                  />
                </span>
                <span class="ranking__share">{{ percent.format(topic.share) }}</span>
                <span class="ranking__points">{{ topic.points }} pkt</span>
              </li>
            </ol>
          </section>

          <section class="analysis__card" aria-labelledby="map-title">
            <h2 id="map-title" class="analysis__card-title">Arkusz pokrojony na tematy</h2>
            <p class="analysis__card-note">
              Cały prostokąt to wszystkie punkty w arkuszu, większe pole to więcej punktów. Kolory są
              takie jak linie na mapie tematów.
            </p>
            <TopicMap
              :exam="exam"
              :ranking="ranking"
              :full-points="analysis.params.full_points"
            />
          </section>

          <section class="analysis__card" aria-labelledby="heatmap-title">
            <h2 id="heatmap-title" class="analysis__card-title">Punkty w każdym arkuszu</h2>
            <p class="analysis__card-note">Im ciemniejsze pole, tym więcej punktów.</p>
            <div class="heatmap__scroll">
              <table class="heatmap">
                <thead>
                  <tr>
                    <th scope="col" class="heatmap__corner">Temat</th>
                    <th v-for="sheet in sheets" :key="sheet.key" scope="col" class="heatmap__sheet">
                      <span class="heatmap__kind">{{ kindName(sheet.kind) }}</span>
                      {{ sheetLabel(sheet) }}
                    </th>
                    <th scope="col" class="heatmap__sheet">Razem</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="topic in ranking" :key="topic.id">
                    <th scope="row" class="heatmap__topic">{{ topic.name }}</th>
                    <td
                      v-for="sheet in sheets"
                      :key="sheet.key"
                      class="heatmap__cell"
                      :class="{ 'heatmap__cell--strong': heat(topic.id, sheet).share > 0.55 }"
                      :style="{ '--share': `${Math.round(heat(topic.id, sheet).share * 100)}%` }"
                    >
                      {{ heat(topic.id, sheet).points || '' }}
                    </td>
                    <td class="heatmap__total">{{ topic.points }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>

          <TaskTypes :exam="exam" :analysis="analysis" :tasks="tasks" />
          <TopicChanges :analysis="analysis" :tasks="tasks" />
        </template>
      </template>
    </main>
  </div>
</template>

<style scoped>
.analysis__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.analysis__home {
  font-weight: 800;
  font-variation-settings: 'wdth' 112;
  letter-spacing: -0.02em;
  text-decoration: none;
}

.analysis__theme {
  margin-right: -0.625rem;
}

.analysis__main {
  display: grid;
  gap: 1.25rem;
  max-width: 64rem;
  margin-inline: auto;
  padding: 2rem var(--gutter) 5rem;
}

.analysis__title {
  font-size: clamp(1.8rem, 1.3rem + 2vw, 2.75rem);
  font-weight: 750;
  font-variation-settings: 'wdth' 90;
  letter-spacing: -0.025em;
  line-height: 1.1;
}

.analysis__lead {
  max-width: 56ch;
  margin-top: 0.5rem;
  color: var(--ink-soft);
  line-height: 1.5;
}

.analysis__exams,
.analysis__filter {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
}

.analysis__exam,
.analysis__chip {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  min-height: 2.75rem;
  padding: 0 1rem;
  border: 1.5px solid var(--hairline);
  border-radius: 999px;
  background: none;
  color: var(--ink);
  font: inherit;
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
}

.analysis__exam:hover,
.analysis__chip:hover {
  border-color: var(--ink);
}

.analysis__exam.router-link-active {
  border-color: var(--accent);
  background: color-mix(in srgb, var(--accent) 12%, transparent);
}

.analysis__marker {
  font-size: 0.9em;
}

.analysis__chip {
  min-height: 2.25rem;
  padding: 0 0.85rem;
  font-size: 0.9375rem;
}

.analysis__chip[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--surface);
}

.analysis__filters {
  display: grid;
  gap: 0.75rem;
}

.analysis__filter-name {
  min-width: 4.5rem;
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.analysis__weight {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.875rem;
  font-variant-numeric: tabular-nums;
}

.analysis__weight input {
  width: 8rem;
  accent-color: var(--accent);
}

.analysis__weight output {
  min-width: 1.75rem;
  font-weight: 700;
}

.analysis__weight-note {
  color: var(--ink-soft);
  font-size: 0.8125rem;
}

.analysis__message {
  color: var(--ink-soft);
}

.analysis__tiles {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr));
  gap: 0.75rem;
}

.analysis__tile,
.analysis__card {
  min-width: 0;
  padding: 1rem 1.125rem 1.125rem;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.analysis__tile dt {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.analysis__tile dd {
  margin-top: 0.25rem;
  font-size: 2rem;
  font-weight: 750;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.02em;
  line-height: 1.1;
}

.analysis__tile--best {
  border-top: 4px solid var(--accent);
}

.analysis__tile--best dd {
  font-size: 1.375rem;
}

.analysis__card-title {
  font-size: 1.0625rem;
  font-weight: 700;
}

.analysis__unchecked {
  padding: 0.625rem 0.875rem;
  border-radius: var(--radius-small);
  background: color-mix(in srgb, var(--map-last) 14%, transparent);
  font-size: 0.875rem;
}

.analysis__card-note {
  margin-top: 0.25rem;
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.ranking {
  display: grid;
  gap: 0.375rem;
  margin-top: 1rem;
  padding: 0;
  list-style: none;
}

.ranking__row {
  display: grid;
  grid-template-columns: 1.75rem minmax(8rem, 14rem) 1fr 3.25rem 3.5rem;
  align-items: center;
  gap: 0.75rem;
  min-height: 2rem;
  font-variant-numeric: tabular-nums;
}

.ranking__place,
.ranking__points {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.ranking__points {
  text-align: right;
}

.ranking__bar {
  height: 0.75rem;
  border-radius: 999px;
  background: var(--track);
  overflow: hidden;
}

.ranking__fill {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--accent);
  transition: transform 0.3s ease;
}

.ranking__share {
  font-weight: 750;
  text-align: right;
}

@media (max-width: 40rem) {
  .ranking__row {
    grid-template-columns: 1.5rem 1fr 3.25rem;
    row-gap: 0.25rem;
  }

  .ranking__bar {
    grid-column: 2 / -1;
    grid-row: 2;
  }

  .ranking__points {
    display: none;
  }
}

.heatmap__scroll {
  margin-top: 1rem;
  overflow-x: auto;
}

.heatmap {
  border-collapse: separate;
  border-spacing: 3px;
  font-variant-numeric: tabular-nums;
}

.heatmap th {
  font-weight: 600;
}

.heatmap__corner,
.heatmap__topic {
  position: sticky;
  left: 0;
  z-index: 1;
  padding-right: 0.75rem;
  background: var(--surface);
  text-align: left;
  white-space: nowrap;
}

.heatmap__corner,
.heatmap__sheet {
  color: var(--ink-soft);
  font-size: 0.75rem;
  vertical-align: bottom;
}

.heatmap__sheet {
  min-width: 3.25rem;
  padding-bottom: 0.25rem;
  white-space: nowrap;
}

.heatmap__kind {
  display: block;
  color: var(--ink);
}

.heatmap__topic {
  font-size: 0.875rem;
}

.heatmap__cell,
.heatmap__total {
  height: 2.25rem;
  border-radius: 0.375rem;
  font-size: 0.875rem;
  text-align: center;
}

.heatmap__cell {
  background: color-mix(in srgb, var(--accent) var(--share), var(--track));
}

.heatmap__cell--strong {
  color: #ffffff;
  font-weight: 700;
}

.heatmap__total {
  font-weight: 750;
}
</style>
