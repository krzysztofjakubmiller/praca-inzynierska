<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { backTo } from '@/backTo'
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import PracticeTask from '@/components/task/PracticeTask.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import { EXAMS } from '@/config/exams'
import { TOPIC_MAPS } from '@/maps'
import { listGroups } from '@/maps/order'
import {
  filtersFromQuery,
  filtersQuery,
  loadTask,
  nextInTopic,
  nextReview,
  randomTask,
  Rejected,
  setTaskOrder,
  taskNumber,
  taskOrder,
  type PracticeMode,
  type PracticeTask as Task,
  type TopicFilter,
} from '@/practice'

// Jedna strona dla trzech trybów: ćwiczenie tematu, powtórki i losowe. Różnią się tylko tym,
// skąd biorą kolejne zadanie i co mówią, gdy zadań zabraknie.
const props = defineProps<{ exam: string; mode: PracticeMode; topic?: string; taskId?: string }>()

const route = useRoute()
const router = useRouter()
const examInfo = computed(() => EXAMS.find((item) => item.id === props.exam)!)
const map = computed(() => TOPIC_MAPS.find((item) => item.examId === props.exam)!)
// Powtórki z panelu tematu na mapie idą najpierw z tego tematu.
const reviewTopic = ref(typeof route.query.temat === 'string' ? route.query.temat : '')
const title = computed(() => {
  if (props.mode === 'powtorka' && reviewTopic.value) {
    return `Powtórki: ${map.value.graph.stations[reviewTopic.value]?.name ?? ''}`
  }
  if (props.mode === 'powtorka') return 'Powtórki'
  if (props.mode === 'losowe') return 'Losowe zadanie'
  return map.value.graph.stations[props.topic ?? '']?.name ?? examInfo.value.name
})

const task = ref<Task | null>(null)
const loaded = ref(false)
const problem = ref('')
const offline = ref(false)
// Ostatnie 3 pominięte albo zrobione zadania nie wracają od razu.
const recent = ref<number[]>([])
// Ćwiczenie: ile nierobionych zostało. Powtórki i losowe: ile zadań ma uczeń w powtórkach.
const count = ref(0)
const leftToday = ref(0)
const extra = ref(false)
const topicTotal = ref(0)
const more = ref(false)
// count liczy też bieżące zadanie, więc to, które jest na ekranie, ma numer o jeden większy
// od liczby zrobionych.
const position = computed(() => topicTotal.value - count.value + 1)
const topics = ref<string[]>([])
const topicFilters = ref<TopicFilter[]>([])
const chosenFilters = ref(filtersFromQuery(route.query.filtry))
// Zadanie wybrane z listy tematu. Po nim ćwiczenie idzie dalej po kolei albo losowo.
const chosen = ref(props.taskId ? Number(props.taskId) : null)
// Po kolei następne jest zadanie po tym, które uczeń właśnie skończył albo pominął.
let finished: number | null = null
const showNumber = computed(() => chosen.value !== null || taskOrder.value === 'po-kolei')

// Każdy temat raz, na pierwszej linii, jak w widoku listy.
const groups = computed(() =>
  listGroups(map.value).map((group) => ({
    line: group.line,
    ids: group.stops.filter((stop) => !stop.repeat).map((stop) => stop.id),
  })),
)

// Z ćwiczenia tematu strzałka wraca do listy zadań tematu, z powtórek i losowych do mapy.
const back = computed(() =>
  props.mode === 'cwiczenie'
    ? {
        to: {
          name: 'topic-tasks',
          params: { exam: props.exam, topic: props.topic },
          query: filtersQuery(chosenFilters.value),
        },
        label: title.value,
      }
    : { to: `/${props.exam}`, label: examInfo.value.name },
)

function lineChosen(ids: string[]) {
  return ids.every((id) => topics.value.includes(id))
}

function toggleLine(ids: string[]) {
  const others = topics.value.filter((id) => !ids.includes(id))
  topics.value = lineChosen(ids) ? others : [...others, ...ids]
}

// Po szybkiej zmianie filtrów albo działów odpowiedź na wcześniejszy wybór może przyjść jako
// ostatnia, więc przepada.
let request = 0

async function fetchNext(mine: number): Promise<Task | null> {
  if (props.mode === 'cwiczenie') {
    const [shown, next] = await Promise.all([
      chosen.value ? loadTask(chosen.value) : null,
      nextInTopic(
        props.exam,
        props.topic ?? '',
        recent.value,
        chosenFilters.value,
        taskOrder.value,
        finished,
      ),
    ])
    if (mine !== request) return null
    topicFilters.value = next.filters
    count.value = next.left
    topicTotal.value = next.total
    return shown ?? next.task
  }
  if (props.mode === 'powtorka') {
    let next = await nextReview(props.exam, more.value, recent.value, reviewTopic.value)
    // Gdy w temacie nie ma już powtórek na dziś, dalej idą powtórki ze wszystkich tematów.
    if (!next.task && reviewTopic.value) {
      reviewTopic.value = ''
      router.replace({ name: 'reviews', params: { exam: props.exam } })
      next = await nextReview(props.exam, more.value, recent.value)
    }
    count.value = next.cards
    leftToday.value = next.left_today
    extra.value = next.extra
    return next.task
  }
  const next = await randomTask(props.exam, topics.value, recent.value)
  if (mine !== request) return null
  count.value = next.cards
  return next.task
}

async function loadNext() {
  const mine = ++request
  problem.value = ''
  offline.value = false
  try {
    const next = await fetchNext(mine)
    if (mine !== request) return
    task.value = next
    loaded.value = true
    window.scrollTo(0, 0)
  } catch (error) {
    if (mine !== request) return
    if (error instanceof Rejected && error.status === 401) {
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    if (error instanceof Rejected) problem.value = error.problems.join(' ')
    else offline.value = true
  }
}

function remember() {
  if (task.value) recent.value = [...recent.value, task.value.id].slice(-3)
  finished = task.value?.id ?? null
  if (chosen.value) {
    chosen.value = null
    router.replace({
      name: 'practice-topic',
      params: { exam: props.exam, topic: props.topic },
      query: filtersQuery(chosenFilters.value),
    })
  }
}

function done() {
  remember()
  loadNext()
}

function skip() {
  remember()
  loadNext()
}

function keepGoing() {
  more.value = true
  loadNext()
}

onMounted(loadNext)
watch(topics, loadNext)
// Filtry zostają w adresie, żeby „Lista zadań” pokazała te same.
watch(chosenFilters, () => {
  chosen.value = null
  finished = null
  router.replace({
    name: 'practice-topic',
    params: { exam: props.exam, topic: props.topic },
    query: filtersQuery(chosenFilters.value),
  })
  loadNext()
})
</script>

<template>
  <div class="practice">
    <header class="practice__top app-bar">
      <a
        class="practice__back"
        :href="router.resolve(back.to).href"
        :style="{ '--marker-fill': `var(--exam-${exam})` }"
        @click.prevent="backTo(router, back.to)"
      >
        <AppIcon name="chevron-left" class="practice__chevron" />
        <StationMarker :shape="examInfo.solid" class="practice__marker" />
        <span class="practice__exam">{{ back.label }}</span>
      </a>
    </header>

    <div class="practice__bar">
      <h1 class="practice__title">{{ title }}</h1>
      <p v-if="task && showNumber && task.number_in_topic" class="practice__count">
        <span>Zadanie</span>
        <strong>{{ taskNumber(task.topic_number, task.number_in_topic) }}</strong>
      </p>
      <p v-else-if="task && mode === 'cwiczenie'" class="practice__count">
        <span>Zadanie</span> <strong>{{ position }} z {{ topicTotal }}</strong>
      </p>
      <p v-else-if="task && mode === 'powtorka' && !more" class="practice__count">
        <span>Na dziś zostało</span> <strong>{{ leftToday }}</strong>
      </p>
      <div
        v-if="mode === 'cwiczenie' && topicTotal"
        class="practice__track"
        role="progressbar"
        aria-label="Zrobione zadania z tematu"
        :aria-valuenow="topicTotal - count"
        aria-valuemin="0"
        :aria-valuemax="topicTotal"
      >
        <span
          :style="{
            width: `${((topicTotal - count) / topicTotal) * 100}%`,
            background: `var(--exam-${exam})`,
          }"
        />
      </div>
      <div v-else class="practice__track" />
    </div>

    <main class="practice__main">
      <details v-if="mode === 'losowe'" class="practice__filters">
        <summary>Działy: {{ topics.length ? `wybrane (${topics.length})` : 'wszystkie' }}</summary>
        <div class="practice__switch" role="group" aria-label="Liczby w zadaniu">
          <button type="button" aria-pressed="true">Oryginał</button>
          <button type="button" aria-pressed="false" disabled>Zmienione liczby</button>
        </div>
        <p class="practice__note">Zmienione liczby pojawią się razem z wariantami zadań.</p>
        <fieldset v-for="group in groups" :key="group.line.id" class="practice__line">
          <legend>
            <label>
              <input
                type="checkbox"
                :checked="lineChosen(group.ids)"
                @change="toggleLine(group.ids)"
              />
              <span
                class="practice__swatch"
                :style="{ background: `var(--line-${group.line.color})` }"
                aria-hidden="true"
              />
              Linia {{ group.line.name }}
            </label>
          </legend>
          <label v-for="id in group.ids" :key="id" class="practice__topic">
            <input v-model="topics" type="checkbox" :value="id" />
            {{ map.graph.stations[id]?.name }}
          </label>
        </fieldset>
      </details>

      <div
        v-if="mode === 'cwiczenie' && topicTotal"
        class="practice__switch practice__order"
        role="group"
        aria-label="Następne zadanie"
      >
        <button
          type="button"
          :aria-pressed="taskOrder === 'po-kolei'"
          @click="setTaskOrder('po-kolei')"
        >
          Po kolei
        </button>
        <button
          type="button"
          :aria-pressed="taskOrder === 'losowo'"
          @click="setTaskOrder('losowo')"
        >
          Losowo
        </button>
      </div>

      <details v-if="mode === 'cwiczenie' && topicFilters.length" class="practice__filters">
        <summary>
          Filtry:
          {{ chosenFilters.length ? `wybrane (${chosenFilters.length})` : 'wszystkie zadania' }}
        </summary>
        <label v-for="filter in topicFilters" :key="filter.code" class="practice__filter">
          <input v-model="chosenFilters" type="checkbox" :value="filter.code" />
          {{ filter.name }}
        </label>
      </details>

      <p v-if="task && extra" class="practice__note">
        Dodatkowe zadanie z tematu przerobionego z korepetytorem
      </p>

      <ServerProblem v-if="offline" @retry="loadNext" />
      <p v-else-if="problem" class="practice__problem" role="alert">{{ problem }}</p>

      <PracticeTask v-else-if="task" :key="task.id" :task="task" :mode="mode" @next="done">
        <template #actions>
          <button type="button" class="practice__skip" @click="skip">Pomiń</button>
        </template>
      </PracticeTask>

      <section v-else-if="loaded" class="practice__empty">
        <template v-if="mode === 'cwiczenie' && !topicTotal">
          <h2>W tym temacie nie ma jeszcze zadań</h2>
          <p>Zadania z arkuszy dochodzą temat po temacie.</p>
          <RouterLink class="button" :to="`/${exam}`">Wróć do mapy</RouterLink>
        </template>
        <template v-else-if="mode === 'cwiczenie' && chosenFilters.length">
          <h2>Wszystkie zadania z wybranych filtrów są zrobione</h2>
          <p>Wybierz inne filtry albo wróć do mapy.</p>
          <RouterLink class="button" :to="`/${exam}`">Wróć do mapy</RouterLink>
        </template>
        <template v-else-if="mode === 'cwiczenie'">
          <h2>Wszystkie zadania z tego tematu są zrobione</h2>
          <p>Wrócą w powtórkach, kiedy przyjdzie na nie pora.</p>
          <RouterLink class="button" :to="`/${exam}`">Wróć do mapy</RouterLink>
        </template>
        <template v-else-if="mode === 'losowe' && topics.length">
          <h2>W wybranych działach nie ma jeszcze zrobionych zadań</h2>
          <p>Losowe zadania pochodzą z tematów, w których już coś było robione.</p>
        </template>
        <template v-else-if="!count">
          <h2>Nie ma jeszcze czego powtarzać</h2>
          <p>Tu wracają zrobione już zadania. Zacznij od „Ćwicz” przy temacie na mapie.</p>
          <RouterLink class="button" :to="`/${exam}`">Wróć do mapy</RouterLink>
        </template>
        <template v-else>
          <h2>Na dziś wystarczy</h2>
          <p>Powtórki na dziś są zrobione. Możesz robić dalej zadania, które wrócą najwcześniej.</p>
          <button type="button" class="button" @click="keepGoing">Rób dalej</button>
        </template>
      </section>
    </main>
  </div>
</template>

<style scoped>
.practice {
  min-height: 100svh;
}

.practice__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.practice__back {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  min-width: 0;
  min-height: 2.75rem;
  margin-left: -0.5rem;
  padding: 0 0.875rem 0 0.25rem;
  border-radius: 999px;
  font-size: 1.0625rem;
  font-weight: 700;
  text-decoration: none;
  transition: background-color 0.2s ease;
}

.practice__back:hover {
  background: var(--hairline);
}

.practice__chevron {
  flex: none;
  width: 1.25rem;
  height: 1.25rem;
}

.practice__marker {
  flex: none;
  font-size: 1.1rem;
}

.practice__exam {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* Temat dużym zwężonym krojem, licznik po prawej, pod spodem tor przez całą szerokość ekranu. */
.practice__bar {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.75rem 1rem;
  align-items: center;
  padding: clamp(1rem, 0.7rem + 1.2vw, 1.75rem) var(--gutter) 0;
}

.practice__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  letter-spacing: 0.003em;
  line-height: 0.95;
  text-transform: uppercase;
  overflow-wrap: anywhere;
}

.practice__count {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-weight: 650;
  white-space: nowrap;
}

.practice__count strong {
  color: var(--ink);
  font-size: clamp(1.35rem, 1.2rem + 0.6vw, 1.75rem);
  font-weight: 800;
  font-stretch: 82%;
  font-variant-numeric: tabular-nums;
}

.practice__track {
  grid-column: 1 / -1;
  height: 0.3rem;
  margin-inline: calc(-1 * var(--gutter));
  background: var(--track);
}

.practice__track span {
  display: block;
  height: 100%;
}

.practice__main {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.25rem;
  align-content: start;
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.practice__note {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

/* Pomijanie to wyjście awaryjne, więc stoi z boku jako zwykły tekst, a nie trzeci przycisk. */
.practice__skip {
  min-height: 2.75rem;
  margin-left: auto;
  padding: 0 0.25rem;
  border: 0;
  background: none;
  color: var(--ink-soft);
  font: inherit;
  font-weight: 650;
  text-decoration: underline;
  text-underline-offset: 0.25em;
  cursor: pointer;
}

.practice__skip:hover {
  color: var(--ink);
}

.practice__problem {
  color: var(--danger);
  font-weight: 600;
}

.practice__empty {
  display: grid;
  justify-items: start;
  gap: 1rem;
  padding-bottom: 3rem;
}

.practice__empty h2 {
  font-size: clamp(1.6rem, 1.2rem + 1.6vw, 2.25rem);
  font-weight: 750;
  font-stretch: 90%;
  line-height: 1.1;
}

.practice__empty p {
  max-width: 44ch;
}

.practice__filters {
  display: grid;
  gap: 1rem;
  padding: 1rem 1.25rem;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.practice__filters summary {
  min-height: 2.75rem;
  align-content: center;
  font-weight: 700;
  cursor: pointer;
}

.practice__filters[open] summary {
  margin-bottom: 0.75rem;
}

/* Jak przełącznik „Mapa | Lista” na stronie egzaminu. */
.practice__switch {
  display: inline-flex;
  gap: 0.25rem;
  padding: 0.25rem;
  border: 1.5px solid var(--hairline);
  border-radius: 999px;
}

.practice__order {
  justify-self: start;
}

.practice__switch button {
  min-height: 2.25rem;
  padding: 0 0.9rem;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: var(--ink);
  font: inherit;
  font-weight: 600;
}

.practice__switch button[aria-pressed='true'] {
  background: var(--ink);
  color: var(--ground);
}

.practice__switch button:disabled {
  color: var(--ink-soft);
}

.practice__line {
  display: grid;
  gap: 0.25rem;
  margin: 0.75rem 0 0;
  padding: 0;
  border: 0;
}

.practice__line legend label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-height: 2.75rem;
  font-weight: 700;
}

.practice__swatch {
  width: 1.5rem;
  height: 0.5rem;
  border-radius: 999px;
}

.practice__topic,
.practice__filter {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-height: 2.75rem;
}

.practice__topic {
  padding-left: 1.75rem;
}
</style>
