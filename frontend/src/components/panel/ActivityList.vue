<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { daysBack, duration, lastSeen, type AccountActivity } from '@/activity'
import { plural } from '@/utils/plural'

const props = defineProps<{
  load: (first: string, last: string) => Promise<AccountActivity[]>
}>()

const PERIODS = [
  { label: 'Dziś', days: 0 },
  { label: '7 dni', days: 6 },
  { label: '30 dni', days: 29 },
]

const first = ref(daysBack(6))
const last = ref(daysBack(0))
const people = ref<AccountActivity[] | null>(null)
const problem = ref('')

async function refresh() {
  if (!first.value || !last.value) return
  problem.value = ''
  try {
    people.value = await props.load(first.value, last.value)
  } catch (error) {
    problem.value = (error as Error).message
  }
}

onMounted(refresh)
watch([first, last], refresh)

function choose(days: number) {
  first.value = daysBack(days)
  last.value = daysBack(0)
}

function tasks(count: number) {
  return `${count} ${plural(count, ['zadanie', 'zadania', 'zadań'])}`
}

function dayName(day: string) {
  return new Date(`${day}T12:00:00`).toLocaleDateString('pl-PL', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  })
}
</script>

<template>
  <div class="activity">
    <div class="activity__period">
      <button
        v-for="period in PERIODS"
        :key="period.days"
        type="button"
        class="button button--quiet"
        :aria-pressed="first === daysBack(period.days) && last === daysBack(0)"
        @click="choose(period.days)"
      >
        {{ period.label }}
      </button>
      <label>Od <input v-model="first" type="date" :max="last" /></label>
      <label>Do <input v-model="last" type="date" :min="first" /></label>
    </div>
    <p v-if="problem" class="activity__problem" role="alert">{{ problem }}</p>

    <details v-for="person in people" :key="person.id" class="activity__person">
      <summary class="activity__summary">
        <strong class="activity__name">{{ person.label }}</strong>
        <span>ostatnio: {{ lastSeen(person.last_seen) }}</span>
        <span>
          {{ tasks(person.tasks) }}<template v-if="person.tasks">, dobrze: {{ person.correct }}</template>
        </span>
        <span v-if="person.minutes">czas: ok. {{ duration(person.minutes) }}</span>
      </summary>
      <p v-if="!person.days.length" class="activity__empty">W tych dniach bez wizyt w aplikacji.</p>
      <ul v-else class="activity__days">
        <li v-for="day in person.days" :key="day.day">
          <strong>{{ dayName(day.day) }}</strong>
          <span v-for="visit in day.visits" :key="visit.start">
            {{ visit.start }}–{{ visit.end }}: {{ tasks(visit.tasks) }}
          </span>
        </li>
      </ul>
    </details>
    <p class="activity__empty">
      Godziny są podane z dokładnością do 10 minut. Przed 25 grudnia 2026 widać tylko chwile
      logowania, rozwiązywania zadań i rozmów z Konduktorem.
    </p>
  </div>
</template>

<style scoped>
.activity {
  display: grid;
  gap: 0.75rem;
  width: 100%;
}

.activity__period {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 0.75rem;
}

.activity__period [aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--surface);
}

.activity__period input {
  padding: 0.45rem 0.7rem;
  border: 2px solid var(--ink);
  border-radius: 0.6rem;
  background: var(--ground);
  color: var(--ink);
  font: inherit;
}

.activity__problem {
  color: var(--danger);
  font-weight: 600;
}

.activity__person {
  border-top: 1px solid var(--hairline);
}

.activity__summary {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1.25rem;
  padding-block: 0.75rem;
  color: var(--ink-soft);
  cursor: pointer;
}

/* Układ flex zabiera strzałkę, którą przeglądarka pokazuje przy rozwijanym wierszu. */
.activity__summary::before {
  content: '+';
  width: 0.75rem;
  color: var(--ink);
  font-weight: 700;
}

.activity__person[open] .activity__summary::before {
  content: '−';
}

.activity__name {
  flex: 1 1 calc(100% - 3rem);
  color: var(--ink);
  overflow-wrap: anywhere;
}

.activity__days {
  display: grid;
  gap: 0.75rem;
  padding: 0 0 1rem 1.75rem;
  list-style: none;
}

.activity__days li {
  display: grid;
  gap: 0.15rem;
}

.activity__empty {
  color: var(--ink-soft);
  font-size: 0.875rem;
}
</style>
