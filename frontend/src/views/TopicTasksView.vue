<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { backTo } from '@/backTo'
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import { EXAMS } from '@/config/exams'
import {
  filtersFromQuery,
  filtersQuery,
  Rejected,
  setTaskOrder,
  taskNumber,
  taskOrder,
  taskSource,
  topicTasks,
  type TopicTask,
  type TopicTasks,
} from '@/practice'
import { TASK_FORMS, plural } from '@/utils/plural'

const props = defineProps<{ exam: string; topic: string }>()

const route = useRoute()
const router = useRouter()
const examInfo = computed(() => EXAMS.find((item) => item.id === props.exam)!)

const data = ref<TopicTasks | null>(null)
const problem = ref('')
const offline = ref(false)
const view = ref<'lista' | 'macierz'>('lista')
const chosenFilters = ref(filtersFromQuery(route.query.filtry))

// Numery zadań zostają te same co bez filtrów, więc 21.7 to zawsze to samo zadanie.
const shownTasks = computed(() => {
  const tasks = data.value?.tasks ?? []
  if (!chosenFilters.value.length) return tasks
  return tasks.filter((task) => task.filters.some((code) => chosenFilters.value.includes(code)))
})

const countText = computed(() => {
  const shown = shownTasks.value.length
  const text = `${shown} ${plural(shown, TASK_FORMS)}`
  return chosenFilters.value.length ? `${text} z ${data.value!.tasks.length}` : text
})

function toggleFilter(code: string) {
  const chosen = chosenFilters.value
  chosenFilters.value = chosen.includes(code)
    ? chosen.filter((item) => item !== code)
    : [...chosen, code]
  router.replace({ query: filtersQuery(chosenFilters.value) })
}

async function load() {
  problem.value = ''
  offline.value = false
  try {
    data.value = await topicTasks(props.exam, props.topic)
  } catch (error) {
    if (error instanceof Rejected && error.status === 401) {
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    if (error instanceof Rejected) problem.value = error.problems.join(' ')
    else offline.value = true
  }
}

onMounted(load)

type ResultKind = 'nierobione' | 'dobrze' | 'czesciowo' | 'zle'

function resultKind(task: TopicTask): ResultKind {
  if (task.points === null) return 'nierobione'
  if (task.points === task.max_points) return 'dobrze'
  return task.points ? 'czesciowo' : 'zle'
}

function resultText(task: TopicTask): string {
  const kind = resultKind(task)
  if (kind === 'czesciowo') return `${task.points} z ${task.max_points} pkt`
  return { nierobione: 'nierobione', dobrze: 'dobrze', zle: 'źle', czesciowo: '' }[kind]
}

function startOfDay(offset: number): Date {
  const now = new Date()
  return new Date(now.getFullYear(), now.getMonth(), now.getDate() + offset)
}

const dayFormat = new Intl.DateTimeFormat('pl', { day: 'numeric', month: 'short' })

function dueToday(task: TopicTask): boolean {
  return !!task.due && new Date(task.due) < startOfDay(1)
}

function reviewText(task: TopicTask): string {
  if (!task.due) return ''
  if (dueToday(task)) return 'powtórka dziś'
  const due = new Date(task.due)
  if (due < startOfDay(2)) return 'wraca jutro'
  return `wraca ${dayFormat.format(due)}`
}

function numberOf(task: TopicTask): string {
  return taskNumber(data.value!.topic.number, task.number_in_topic)
}

function link(task: TopicTask) {
  return {
    name: 'practice-task',
    params: { exam: props.exam, topic: props.topic, taskId: task.id },
    query: filtersQuery(chosenFilters.value),
  }
}
</script>

<template>
  <div class="topic-tasks">
    <header class="topic-tasks__top app-bar">
      <a
        class="topic-tasks__back"
        :href="`/${exam}`"
        :style="{ '--marker-fill': `var(--exam-${exam})` }"
        @click.prevent="backTo(router, `/${exam}`)"
      >
        <AppIcon name="chevron-left" class="topic-tasks__chevron" />
        <StationMarker :shape="examInfo.solid" class="topic-tasks__marker" />
        <span class="topic-tasks__exam">{{ examInfo.name }}</span>
      </a>
    </header>

    <main class="topic-tasks__main">
      <ServerProblem v-if="offline" @retry="load" />
      <p v-else-if="problem" class="topic-tasks__problem" role="alert">{{ problem }}</p>

      <template v-else-if="data">
        <div class="topic-tasks__head">
          <h1 class="topic-tasks__title">{{ data.topic.number }}. {{ data.topic.name }}</h1>
          <p class="topic-tasks__count">{{ countText }}</p>
        </div>

        <div
          v-if="data.filters.length"
          class="topic-tasks__filters"
          role="group"
          aria-label="Filtry zadań"
        >
          <button
            v-for="filter in data.filters"
            :key="filter.code"
            type="button"
            :aria-pressed="chosenFilters.includes(filter.code)"
            @click="toggleFilter(filter.code)"
          >
            {{ filter.name }}
          </button>
        </div>

        <div class="topic-tasks__tools">
          <div class="topic-tasks__switch" role="group" aria-label="Widok zadań">
            <button type="button" :aria-pressed="view === 'lista'" @click="view = 'lista'">
              Lista
            </button>
            <button type="button" :aria-pressed="view === 'macierz'" @click="view = 'macierz'">
              Macierz
            </button>
          </div>
          <div class="topic-tasks__switch" role="group" aria-label="Następne zadanie">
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
          <RouterLink
            v-if="data.tasks.length"
            class="button topic-tasks__practice"
            :to="{
              name: 'practice-topic',
              params: { exam, topic },
              query: filtersQuery(chosenFilters),
            }"
          >
            Ćwicz
          </RouterLink>
        </div>

        <p v-if="!data.tasks.length" class="topic-tasks__empty">
          W tym temacie nie ma jeszcze zadań. Zadania z arkuszy dochodzą temat po temacie.
        </p>

        <ol v-else-if="view === 'lista'" class="topic-tasks__list">
          <li v-for="task in shownTasks" :key="task.id">
            <RouterLink class="topic-tasks__row" :to="link(task)">
              <strong class="topic-tasks__number">{{ numberOf(task) }}</strong>
              <span class="topic-tasks__source">{{ taskSource(task) }}</span>
              <span class="topic-tasks__result" :class="`topic-tasks--${resultKind(task)}`">
                {{ resultText(task) }}
              </span>
              <span
                class="topic-tasks__review"
                :class="{ 'topic-tasks__review--today': dueToday(task) }"
              >
                {{ reviewText(task) }}
              </span>
            </RouterLink>
          </li>
        </ol>

        <template v-else>
          <ol class="topic-tasks__grid">
            <li v-for="task in shownTasks" :key="task.id">
              <RouterLink
                class="topic-tasks__tile"
                :class="`topic-tasks--${resultKind(task)}`"
                :to="link(task)"
                :title="`${taskSource(task)}, ${resultText(task)}`"
                :aria-label="`${numberOf(task)}, ${taskSource(task)}, ${resultText(task)}${task.due ? `, ${reviewText(task)}` : ''}`"
              >
                {{ task.number_in_topic }}
                <span v-if="dueToday(task)" class="topic-tasks__dot" aria-hidden="true" />
              </RouterLink>
            </li>
          </ol>
          <p class="topic-tasks__legend">
            <span class="topic-tasks--dobrze">dobrze</span>
            <span class="topic-tasks--czesciowo">część punktów</span>
            <span class="topic-tasks--zle">źle</span>
            <span><span class="topic-tasks__dot" aria-hidden="true" /> powtórka dziś</span>
          </p>
        </template>
      </template>
    </main>
  </div>
</template>

<style scoped>
.topic-tasks {
  min-height: 100svh;
}

.topic-tasks__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.topic-tasks__back {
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
}

.topic-tasks__back:hover {
  background: var(--hairline);
}

.topic-tasks__chevron {
  flex: none;
  width: 1.25rem;
  height: 1.25rem;
}

.topic-tasks__marker {
  flex: none;
  font-size: 1.1rem;
}

.topic-tasks__exam {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.topic-tasks__main {
  display: grid;
  gap: 1.25rem;
  align-content: start;
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1rem, 0.7rem + 1.2vw, 1.75rem) var(--gutter) 4rem;
}

.topic-tasks__head {
  display: grid;
  gap: 0.35rem;
}

.topic-tasks__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
  overflow-wrap: anywhere;
}

.topic-tasks__count {
  color: var(--ink-soft);
  font-weight: 650;
}

/* Kilka filtrów naraz, więc przyciski włączane osobno, a nie jeden przełącznik. */
.topic-tasks__filters {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.topic-tasks__filters button {
  min-height: 2.75rem;
  padding: 0 1rem;
  border: 1.5px solid var(--hairline);
  border-radius: 999px;
  background: var(--surface);
  color: var(--ink);
  font: inherit;
  font-size: 0.9375rem;
  font-weight: 600;
  cursor: pointer;
}

.topic-tasks__filters button[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--ground);
}

.topic-tasks__tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.topic-tasks__switch {
  display: inline-flex;
  height: 2.75rem;
  padding: 0.125rem;
  border: 1.5px solid var(--hairline);
  border-radius: 999px;
}

.topic-tasks__switch button {
  padding: 0 1rem;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: var(--ink);
  font: inherit;
  font-size: 0.9375rem;
  font-weight: 600;
  cursor: pointer;
}

.topic-tasks__switch button[aria-pressed='true'] {
  background: var(--ink);
  color: var(--ground);
}

.topic-tasks__list {
  display: grid;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
  list-style: none;
  padding: 0;
}

.topic-tasks__list li + li {
  border-top: 1px solid var(--hairline);
}

/* Telefon: numer i źródło w górnym wierszu, wynik i powtórka pod nimi. */
.topic-tasks__row {
  display: grid;
  grid-template-columns: 3.5rem minmax(0, 1fr) auto;
  gap: 0.15rem 0.75rem;
  align-items: baseline;
  min-height: 3.5rem;
  padding: 0.75rem 1rem;
  color: var(--ink);
  text-decoration: none;
}

.topic-tasks__row:hover {
  background: var(--hairline);
}

.topic-tasks__number {
  font-variant-numeric: tabular-nums;
  font-weight: 800;
}

.topic-tasks__source {
  grid-column: 2 / -1;
}

.topic-tasks__result {
  grid-column: 2;
  font-size: 0.875rem;
  font-weight: 650;
}

.topic-tasks__review {
  color: var(--ink-soft);
  font-size: 0.875rem;
  text-align: right;
}

.topic-tasks__review--today {
  color: var(--ink);
  font-weight: 700;
}

@media (min-width: 40rem) {
  .topic-tasks__row {
    grid-template-columns: 3.5rem minmax(0, 1fr) 7rem 8rem;
    align-items: center;
  }

  .topic-tasks__source,
  .topic-tasks__result {
    grid-column: auto;
  }
}

.topic-tasks--nierobione {
  color: var(--ink-soft);
}

.topic-tasks--dobrze {
  color: var(--correct);
}

.topic-tasks--czesciowo {
  color: var(--ink);
}

.topic-tasks--zle {
  color: var(--danger);
}

.topic-tasks__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(3.25rem, 1fr));
  gap: 0.5rem;
  list-style: none;
  padding: 0;
}

.topic-tasks__tile {
  position: relative;
  display: grid;
  place-items: center;
  aspect-ratio: 1;
  border: 2px solid currentColor;
  border-radius: var(--radius-small);
  background: var(--surface);
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  text-decoration: none;
}

.topic-tasks__tile.topic-tasks--nierobione {
  border-color: var(--hairline);
  color: var(--ink);
}

.topic-tasks__tile.topic-tasks--dobrze,
.topic-tasks__tile.topic-tasks--zle {
  background: color-mix(in srgb, currentColor 14%, var(--surface));
}

.topic-tasks__dot {
  display: inline-block;
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 50%;
  background: var(--ink);
}

.topic-tasks__tile .topic-tasks__dot {
  position: absolute;
  top: 0.3rem;
  right: 0.3rem;
}

.topic-tasks__legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 650;
}

.topic-tasks__empty {
  max-width: 44ch;
}

.topic-tasks__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
