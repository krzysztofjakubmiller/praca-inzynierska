<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import MathText from '@/components/task/MathText.vue'
import { Rejected } from '@/practice'
import { formatTime, loadResult, sheetTitle, type SheetResult, type SheetResultTask } from '@/sheets'

const props = defineProps<{ exam: string; id: string }>()

const router = useRouter()
const result = ref<SheetResult | null>(null)
const problem = ref('')
const offline = ref(false)

// Wspólna skala pasków czasu: najdłuższy czas, plan albo średnia w arkuszu.
const scale = computed(() =>
  Math.max(
    1,
    ...(result.value?.tasks ?? []).flatMap((task) => [
      task.seconds,
      task.plan_seconds,
      task.average_seconds ?? 0,
    ]),
  ),
)
// Zadania, przy których uczeń najbardziej przekroczył plan: tam warto ćwiczyć tempo.
const slowest = computed(() =>
  [...(result.value?.tasks ?? [])]
    .filter((task) => task.seconds - task.plan_seconds >= 60)
    .sort((a, b) => b.seconds - b.plan_seconds - (a.seconds - a.plan_seconds))
    .slice(0, 3),
)

function number(task: SheetResultTask): string {
  return task.subnumber ? `${task.number}.${task.subnumber}` : `${task.number}`
}

function given(task: SheetResultTask): string {
  if (task.answer_format === 'otwarte') {
    const answers = (task.answers ?? []).filter((answer) => answer)
    return answers.length ? answers.map((answer) => `$${answer}$`).join('; ') : 'brak'
  }
  return task.answer?.trim() ? task.answer.split('').join(', ') : 'brak'
}

function key(task: SheetResultTask): string {
  return task.answer_format === 'otwarte' ? task.key : task.key.split('').join(', ')
}

function percent(part: number, whole: number): string {
  return `${Math.round((part / whole) * 100)}%`
}

async function load() {
  problem.value = ''
  offline.value = false
  try {
    result.value = await loadResult(Number(props.id))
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
</script>

<template>
  <div class="result" :style="{ '--exam': `var(--exam-${exam})` }">
    <header class="result__top app-bar">
      <RouterLink class="result__back" :to="{ name: 'sheets', params: { exam } }">
        <AppIcon name="chevron-left" class="result__chevron" />
        Arkusze
      </RouterLink>
    </header>

    <main class="result__main">
      <ServerProblem v-if="offline" @retry="load" />
      <p v-else-if="problem" class="result__problem" role="alert">{{ problem }}</p>

      <template v-else-if="result">
        <h1 class="result__title">{{ sheetTitle(result) }}</h1>

        <section class="result__card result__summary">
          <p class="result__score">
            <strong>{{ result.points }}</strong> z {{ result.max_points }} pkt
            <span>{{ percent(result.points, result.max_points) }}</span>
          </p>
          <p>
            Czas: {{ formatTime(result.used_seconds) }} z {{ formatTime(result.minutes * 60) }}
          </p>
          <p v-if="slowest.length" class="result__hint">
            Najwięcej ponad plan:
            {{
              slowest
                .map((task) => `zad. ${number(task)} (+${formatTime(task.seconds - task.plan_seconds)})`)
                .join(', ')
            }}.
          </p>
          <p class="result__hint">
            Plan to czas egzaminu rozłożony na zadania według punktów. Średnia to czas innych
            uczniów, gdy zadanie zrobiły co najmniej 3 osoby.
          </p>
        </section>

        <ol class="result__tasks">
          <li v-for="task in result.tasks" :key="task.solution_id" class="result__card result__task">
            <div class="result__head">
              <h2 class="result__name">Zadanie {{ number(task) }}</h2>
              <span
                class="result__points"
                :class="{
                  'result__points--full': task.points === task.max_points,
                  'result__points--none': task.points === 0,
                }"
              >
                {{ task.points }}/{{ task.max_points }} pkt
              </span>
            </div>
            <p class="result__hint">{{ task.topic_name }}</p>
            <p class="result__answer">
              Twoja odpowiedź: <MathText :text="given(task)" />
              <template v-if="task.points < task.max_points">
                · poprawna: <MathText :text="key(task)" />
              </template>
            </p>

            <div class="result__times">
              <div class="result__bar" aria-hidden="true">
                <span class="result__used" :style="{ width: percent(task.seconds, scale) }" />
                <span class="result__mark" :style="{ left: percent(task.plan_seconds, scale) }" />
              </div>
              <p>
                <strong>{{ formatTime(task.seconds) }}</strong>
                · plan {{ formatTime(task.plan_seconds) }}
                <template v-if="task.average_seconds !== null">
                  · średnio {{ formatTime(task.average_seconds) }}
                </template>
              </p>
            </div>

            <RouterLink
              class="result__link"
              :to="{
                name: 'practice-task',
                params: { exam, topic: task.topic, taskId: task.task_id },
              }"
            >
              Zobacz zadanie
            </RouterLink>
          </li>
        </ol>
      </template>
    </main>
  </div>
</template>

<style scoped>
.result {
  min-height: 100svh;
}

.result__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.result__back {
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

.result__back:hover {
  background: var(--hairline);
}

.result__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.result__main {
  display: grid;
  gap: 1rem;
  align-content: start;
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.result__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
}

.result__card {
  display: grid;
  gap: 0.6rem;
  padding: clamp(1.25rem, 1rem + 1vw, 1.75rem);
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.result__score {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  font-size: 1.125rem;
  font-weight: 650;
}

.result__score strong {
  font-size: clamp(2.25rem, 1.8rem + 2vw, 3.25rem);
  font-weight: 800;
  font-stretch: 82%;
  line-height: 1;
}

.result__score span {
  color: var(--ink-soft);
}

.result__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.result__tasks {
  display: grid;
  gap: 0.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.result__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
}

.result__name {
  font-size: 1.125rem;
  font-weight: 750;
}

.result__points {
  font-weight: 750;
  font-variant-numeric: tabular-nums;
}

.result__points--full {
  color: var(--correct);
}

.result__points--none {
  color: var(--danger);
}

.result__times {
  display: grid;
  gap: 0.35rem;
  font-variant-numeric: tabular-nums;
}

/* Pasek to czas przy zadaniu, kreska to plan, w jednej skali dla całego arkusza. */
.result__bar {
  position: relative;
  height: 0.5rem;
  border-radius: 999px;
  background: var(--track);
}

.result__used {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--exam);
}

.result__mark {
  position: absolute;
  top: -0.25rem;
  width: 2px;
  height: 1rem;
  background: var(--ink);
}

.result__link {
  justify-self: start;
  font-size: 0.9375rem;
  font-weight: 650;
  text-underline-offset: 0.25em;
}

.result__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
