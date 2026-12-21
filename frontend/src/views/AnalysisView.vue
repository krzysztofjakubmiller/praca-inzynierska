<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import {
  loadAnalysis,
  rankTopics,
  sheetKey,
  sheetsOf,
  type Analysis,
  type Sheet,
} from '@/analysis'
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import { EXAMS, type Exam } from '@/config/exams'
import { myExams, profile } from '@/profile'

const props = defineProps<{ exam: Exam['id'] }>()

// Terminy dodatkowe i poprawkowe są powtórzeniem majowych, więc liczą się maj i arkusze próbne.
const KINDS = ['maj', 'probny']
const MONTHS = ['', 'sty', 'lut', 'mar', 'kwi', 'maj', 'cze', 'lip', 'sie', 'wrz', 'paź', 'lis', 'gru']
// Tyle tematów z początku listy dostaje osobną kartę.
const FIRST = 5

const examInfo = computed(() => EXAMS.find((item) => item.id === props.exam)!)
const exams = computed(() => (profile.value ? myExams.value : EXAMS))
const analysis = ref<Analysis | null>(null)
const failed = ref(false)

watch(
  () => props.exam,
  async (exam) => {
    analysis.value = null
    failed.value = false
    try {
      analysis.value = await loadAnalysis(exam)
    } catch {
      failed.value = true
    }
  },
  { immediate: true },
)

const tasks = computed(() =>
  (analysis.value?.tasks ?? []).filter((task) => KINDS.includes(task.kind)),
)
const sheets = computed(() => sheetsOf(tasks.value))
const ranking = computed(() => (analysis.value ? rankTopics(analysis.value, tasks.value) : []))
const fullPoints = computed(() => analysis.value?.params.full_points ?? 0)
const firstPoints = computed(() =>
  Math.round(ranking.value.slice(0, FIRST).reduce((sum, topic) => sum + topic.points, 0)),
)
const groups = computed(() => [
  { title: 'Zacznij od tych', topics: ranking.value.slice(0, FIRST) },
  { title: 'Potem te', topics: ranking.value.slice(FIRST) },
])
const years = computed(() => {
  const list = sheets.value
  return `${list[0]!.year}–${list[list.length - 1]!.year}`
})
const olderYears = computed(() => {
  const from = analysis.value?.params.full_weight_from ?? 0
  return [...new Set(sheets.value.map((sheet) => sheet.year))].filter((year) => year < from)
})

const pointsAt = computed(() => {
  const sums = new Map<string, number>()
  for (const task of tasks.value) {
    const key = `${task.topic_id}/${sheetKey(task)}`
    sums.set(key, (sums.get(key) ?? 0) + task.points)
  }
  return sums
})

const sheetLabel = (sheet: Sheet) =>
  `${sheet.kind === 'probny' ? `próbny ${MONTHS[sheet.month]}` : 'maj'} ${sheet.year}`

const decimal = new Intl.NumberFormat('pl-PL', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
</script>

<template>
  <div class="analysis" :style="{ '--marker-fill': `var(--exam-${exam})` }">
    <header class="analysis__top app-bar">
      <RouterLink class="analysis__back" :to="profile ? `/${exam}` : '/'">
        <AppIcon name="chevron-left" class="analysis__chevron" />
        <template v-if="profile">
          <StationMarker :shape="examInfo.solid" class="analysis__marker" />
          <span>{{ examInfo.name }}</span>
        </template>
        <span v-else>Strona główna</span>
      </RouterLink>
    </header>

    <main class="analysis__main">
      <h1 class="analysis__title">Analiza arkuszy</h1>

      <nav v-if="exams.length > 1" class="analysis__exams" aria-label="Egzamin">
        <RouterLink
          v-for="item in exams"
          :key="item.id"
          class="analysis__exam"
          :to="{ name: 'analysis', params: { exam: item.id } }"
        >
          {{ item.name }}
        </RouterLink>
      </nav>

      <p v-if="failed" class="analysis__note">Nie udało się wczytać danych. Odśwież stronę.</p>
      <p v-else-if="!analysis" class="analysis__note">Wczytywanie…</p>
      <p v-else-if="!ranking.length" class="analysis__note">Nie ma jeszcze arkuszy tego egzaminu.</p>

      <template v-else>
        <p class="analysis__lead">
          {{ FIRST }} tematów daje około <strong>{{ firstPoints }} z {{ fullPoints }} punktów</strong>.
          Od nich najlepiej zacząć.
        </p>

        <section v-for="(group, index) in groups" :key="group.title" class="analysis__card">
          <h2 class="analysis__heading">{{ group.title }}</h2>
          <ol class="analysis__topics" :start="index ? FIRST + 1 : 1">
            <li v-for="topic in group.topics" :key="topic.id">
              <component
                :is="profile ? 'RouterLink' : 'div'"
                class="analysis__topic"
                v-bind="
                  profile ? { to: { name: 'practice-topic', params: { exam, topic: topic.code } } } : {}
                "
              >
                <span class="analysis__name">{{ topic.name }}</span>
                <span class="analysis__points">{{ decimal.format(topic.points) }} pkt</span>
                <span class="analysis__track" aria-hidden="true">
                  <span
                    class="analysis__bar"
                    :class="{ 'analysis__bar--later': index }"
                    :style="{ width: `${(topic.points / ranking[0]!.points) * 100}%` }"
                  />
                </span>
                <span class="analysis__often">
                  był w {{ topic.sheets }} z {{ sheets.length }} arkuszy
                </span>
              </component>
            </li>
          </ol>
        </section>

        <p class="analysis__note">
          Punkty mówią, ile z {{ fullPoints }} punktów przypada na temat w typowym arkuszu. Policzone z
          {{ sheets.length }} arkuszy CKE, majowych i próbnych, z lat {{ years }}.
          <template v-if="olderYears.length">
            Arkusze z lat {{ olderYears.join(' i ') }} liczą się w połowie, bo od 2025 matura ma nową
            formę.
          </template>
          <template v-if="profile">Dotknij tematu, żeby go poćwiczyć.</template>
        </p>

        <details class="analysis__card analysis__details">
          <summary>Punkty w każdym arkuszu</summary>
          <div class="analysis__scroll" tabindex="0" role="region" aria-label="Punkty w każdym arkuszu">
            <table class="analysis__table">
              <thead>
                <tr>
                  <th scope="col">Temat</th>
                  <th v-for="sheet in sheets" :key="sheet.key" scope="col">{{ sheetLabel(sheet) }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="topic in ranking" :key="topic.id">
                  <th scope="row">{{ topic.name }}</th>
                  <td v-for="sheet in sheets" :key="sheet.key">
                    {{ pointsAt.get(`${topic.id}/${sheet.key}`) ?? '' }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </details>
      </template>
    </main>
  </div>
</template>

<style scoped>
.analysis {
  min-height: 100svh;
}

.analysis__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.analysis__back {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  min-height: 2.75rem;
  margin-left: -0.5rem;
  padding: 0 0.875rem 0 0.25rem;
  border-radius: 999px;
  font-size: 1.0625rem;
  font-weight: 700;
  text-decoration: none;
}

.analysis__back:hover {
  background: var(--hairline);
}

.analysis__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.analysis__marker {
  font-size: 1.1rem;
}

.analysis__main {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1rem;
  max-width: 44rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.analysis__title {
  font-size: clamp(2rem, 1.4rem + 2.4vw, 3.2rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
}

.analysis__lead {
  font-size: 1.125rem;
  line-height: 1.45;
}

.analysis__note {
  color: var(--ink-soft);
  font-size: 0.9375rem;
  line-height: 1.5;
}

.analysis__exams {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.analysis__exam {
  display: inline-flex;
  align-items: center;
  min-height: 2.75rem;
  padding: 0 1.1rem;
  border: 2px solid var(--hairline);
  border-radius: 999px;
  font-weight: 650;
  text-decoration: none;
}

.analysis__exam:hover {
  border-color: var(--ink);
}

.analysis__exam.router-link-active {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--ground);
}

.analysis__card {
  padding: 1.25rem;
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.analysis__heading {
  font-size: 1.25rem;
  font-weight: 750;
}

.analysis__topics {
  margin: 0.5rem 0 0;
  padding: 0;
  list-style: none;
}

.analysis__topic {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.3rem 1rem;
  align-items: baseline;
  padding: 0.65rem 0;
  text-decoration: none;
}

a.analysis__topic:hover .analysis__name {
  text-decoration: underline;
  text-underline-offset: 0.2em;
}

.analysis__name {
  font-weight: 650;
  line-height: 1.25;
}

.analysis__points {
  font-weight: 750;
  font-variant-numeric: tabular-nums;
}

.analysis__track,
.analysis__often {
  grid-column: 1 / -1;
}

.analysis__track {
  height: 0.75rem;
  border-radius: 999px;
  background: var(--track);
}

.analysis__bar {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--marker-fill);
}

.analysis__bar--later {
  opacity: 0.55;
}

.analysis__often {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.analysis__details summary {
  min-height: 1.75rem;
  font-weight: 700;
  cursor: pointer;
}

.analysis__scroll {
  margin-top: 1rem;
  overflow-x: auto;
}

.analysis__table {
  border-collapse: collapse;
  font-size: 0.875rem;
  font-variant-numeric: tabular-nums;
}

.analysis__table th,
.analysis__table td {
  padding: 0.5rem 0.6rem;
  border-bottom: 1px solid var(--hairline);
  text-align: center;
}

.analysis__table thead th {
  min-width: 4rem;
  color: var(--ink-soft);
  font-weight: 600;
  vertical-align: bottom;
}

.analysis__table th:first-child {
  position: sticky;
  left: 0;
  min-width: 8rem;
  background: var(--surface);
  text-align: left;
}
</style>
