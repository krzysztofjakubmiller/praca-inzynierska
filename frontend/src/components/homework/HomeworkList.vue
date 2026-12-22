<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { EXAMS } from '@/config/exams'
import {
  deadlineText,
  homeworkLink,
  homeworkTitle,
  isOverdue,
  KIND_NAMES,
  progressText,
  taskLink,
  type Homework,
} from '@/homework'

// U korepetytora lista nie ma linków do ćwiczeń, za to pracę można zmienić albo cofnąć.
const props = defineProps<{ works: Homework[]; forTutor?: boolean }>()
const emit = defineEmits<{ edit: [work: Homework]; remove: [work: Homework] }>()

// Odliczanie do terminu idzie dalej, gdy strona jest otwarta.
const now = ref(new Date())
let timer = 0
onMounted(() => (timer = window.setInterval(() => (now.value = new Date()), 30_000)))
onBeforeUnmount(() => clearInterval(timer))

const groups = computed(() => {
  const overdue = props.works.filter((work) => isOverdue(work, now.value))
  return [
    { title: 'Zaległe', works: overdue },
    {
      title: 'Do zrobienia',
      works: props.works.filter((work) => !work.finished && !overdue.includes(work)),
    },
    { title: 'Zrobione', works: props.works.filter((work) => work.finished).reverse() },
  ].filter((group) => group.works.length)
})

const manyExams = computed(() => new Set(props.works.map((work) => work.exam)).size > 1)

function examName(id: string): string {
  return EXAMS.find((exam) => exam.id === id)!.name
}

function day(moment: string): string {
  return new Date(moment).toLocaleDateString('pl-PL', { day: 'numeric', month: 'long' })
}

function dayAndTime(moment: string): string {
  return new Date(moment).toLocaleString('pl-PL', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function percent(work: Homework): number {
  return Math.min(100, (100 * work.done) / work.total!)
}

function buttonText(work: Homework): string {
  if (work.result) return 'Zobacz wynik'
  return work.done && !work.finished ? 'Kontynuuj' : 'Otwórz'
}
</script>

<template>
  <section v-for="group in groups" :key="group.title" class="homework-group">
    <h2 class="homework-group__title">{{ group.title }} ({{ group.works.length }})</h2>
    <ul class="homework-group__list">
      <li
        v-for="work in group.works"
        :key="work.id"
        class="homework"
        :class="{
          'homework--overdue': isOverdue(work, now),
          'homework--finished': work.finished,
        }"
        :style="{ '--marker-fill': `var(--exam-${work.exam})` }"
      >
        <div class="homework__head">
          <p class="homework__kind">
            {{ work.whole_topic ? 'Cały temat' : KIND_NAMES[work.kind]
            }}<template v-if="manyExams"> · {{ examName(work.exam) }}</template>
          </p>
          <p v-if="deadlineText(work, now)" class="homework__left">{{ deadlineText(work, now) }}</p>
        </div>
        <h3 class="homework__title">{{ homeworkTitle(work) }}</h3>
        <p v-if="work.message" class="homework__message">{{ work.message }}</p>
        <p class="homework__dates">
          Zadane {{ day(work.created_at) }}
          <template v-if="work.due_at"> · termin: {{ dayAndTime(work.due_at) }}</template>
        </p>

        <ul v-if="work.tasks.length" class="homework__tasks">
          <li v-for="task in work.tasks" :key="task.id">
            <component
              :is="forTutor ? 'span' : 'RouterLink'"
              class="homework__task"
              :class="{
                'homework__task--correct': task.correct,
                'homework__task--wrong': task.done && !task.correct,
              }"
              v-bind="forTutor ? {} : { to: taskLink(work, task.id) }"
              :aria-label="`Zadanie ${task.number}, ${
                task.correct ? 'dobrze' : task.done ? 'źle' : 'niezrobione'
              }`"
            >
              {{ task.number }}
              <span v-if="task.done" aria-hidden="true">{{ task.correct ? '✓' : '✗' }}</span>
            </component>
          </li>
        </ul>

        <div class="homework__bottom">
          <div class="homework__progress">
            <p>{{ progressText(work) }}</p>
            <span v-if="work.available && work.total" class="homework__track">
              <span class="homework__bar" :style="{ width: `${percent(work)}%` }" />
            </span>
          </div>
          <div v-if="forTutor" class="homework__actions">
            <button
              v-if="work.available"
              type="button"
              class="button button--quiet homework__button"
              @click="emit('edit', work)"
            >
              Zmień
            </button>
            <button
              type="button"
              class="button button--quiet homework__button"
              @click="emit('remove', work)"
            >
              Cofnij
            </button>
          </div>
          <RouterLink
            v-else-if="homeworkLink(work)"
            class="button homework__button"
            :class="{ 'button--quiet': work.finished }"
            :to="homeworkLink(work)!"
          >
            {{ buttonText(work) }}
            <AppIcon name="chevron-right" class="homework__chevron" />
          </RouterLink>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.homework-group {
  display: grid;
  gap: 0.75rem;
}

.homework-group__title {
  font-size: 1.125rem;
  font-weight: 750;
}

.homework-group__list {
  display: grid;
  gap: 0.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.homework {
  display: grid;
  gap: 0.5rem;
  padding: 1.25rem 1.5rem;
  border: 2px solid transparent;
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.homework--overdue {
  border-color: var(--danger);
}

.homework__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.35rem 1rem;
}

.homework__kind,
.homework__dates {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.homework__left {
  padding: 0.2rem 0.75rem;
  border-radius: 999px;
  background: var(--track);
  font-size: 0.9375rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.homework--overdue .homework__left {
  background: var(--danger);
  color: var(--surface);
}

.homework__title {
  font-size: 1.25rem;
  font-weight: 750;
  overflow-wrap: anywhere;
}

.homework__message {
  padding-left: 0.75rem;
  border-left: 3px solid var(--marker-fill);
  overflow-wrap: anywhere;
  white-space: pre-line;
}

.homework__tasks {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 0.25rem 0;
  padding: 0;
  list-style: none;
}

.homework__task {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  min-height: 2.75rem;
  padding-inline: 0.9rem;
  border: 2px solid var(--hairline);
  border-radius: 999px;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
  text-decoration: none;
}

a.homework__task:hover {
  border-color: var(--ink);
}

.homework__task--correct {
  border-color: var(--correct);
  color: var(--correct);
}

.homework__task--wrong {
  border-color: var(--danger);
  color: var(--danger);
}

.homework__bottom {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem 1.5rem;
}

.homework__progress {
  display: grid;
  flex: 1 1 12rem;
  gap: 0.35rem;
  font-weight: 600;
}

.homework__track {
  height: 0.5rem;
  border-radius: 999px;
  background: var(--track);
  overflow: hidden;
}

.homework__bar {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--marker-fill);
}

.homework__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.homework__button {
  min-height: 2.75rem;
}

.homework__chevron {
  width: 1.1rem;
  height: 1.1rem;
}
</style>
