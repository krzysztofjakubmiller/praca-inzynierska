<script setup lang="ts">
import { computed, ref } from 'vue'
import SheetAnalysis from '@/components/sheet/SheetAnalysis.vue'
import MathText from '@/components/task/MathText.vue'
import {
  finalPoints,
  formatTime,
  keyText,
  scoreGroups,
  sheetTitle,
  taskNumber,
  type SheetResult,
  type SheetResultTask,
} from '@/sheets'

// Wynik arkusza dla ucznia, dla właściciela w panelu i później dla korepetytora. Każdy z nich
// dokłada pod zadaniem swoje przyciski przez slot task. Z savePoints przy zadaniach otwartych
// jest pole na własną ocenę: ucznia (mine) albo admina.
const props = defineProps<{
  result: SheetResult
  mine: boolean
  savePoints?: (taskId: number, points: number | null) => Promise<SheetResult>
}>()

const savingPoints = ref<number | null>(null)
const pointsProblem = ref<number | null>(null)

function ownPoints(task: SheetResultTask): number | null {
  return props.mine ? task.student_points : task.admin_points
}

async function setPoints(task: SheetResultTask, value: string) {
  savingPoints.value = task.task_id
  pointsProblem.value = null
  try {
    const saved = await props.savePoints!(task.task_id, value ? Number(value) : null)
    const fresh = saved.tasks.find((item) => item.task_id === task.task_id)!
    task.student_points = fresh.student_points
    task.admin_points = fresh.admin_points
  } catch {
    pointsProblem.value = task.task_id
  } finally {
    savingPoints.value = null
  }
}

// Wszystkie oceny zadania otwartego, żeby było widać, kto ile dał i czy konduktor w ogóle oceniał.
function grades(task: SheetResultTask): string {
  const parts = [
    task.tutor_graded
      ? `Konduktor: ${task.points} pkt`
      : `Konduktor nie oceniał, program: ${task.points} pkt`,
  ]
  if (task.student_points !== null) {
    parts.push(`${props.mine ? 'Ty' : 'Uczeń'}: ${task.student_points} pkt`)
  }
  if (task.admin_points !== null) parts.push(`Administrator: ${task.admin_points} pkt`)
  return parts.join(' · ')
}

// Wspólna skala pasków czasu: najdłuższy czas, plan albo średnia w arkuszu.
const scale = computed(() =>
  Math.max(
    1,
    ...props.result.tasks.flatMap((task) => [
      task.seconds,
      task.plan_seconds,
      task.average_seconds ?? 0,
    ]),
  ),
)
const groups = computed(() => scoreGroups(props.result.tasks))
// Zadania, przy których uczeń najbardziej przekroczył plan: tam warto ćwiczyć tempo.
const slowest = computed(() =>
  [...props.result.tasks]
    .filter((task) => task.seconds - task.plan_seconds >= 60)
    .sort((a, b) => b.seconds - b.plan_seconds - (a.seconds - a.plan_seconds))
    .slice(0, 3),
)

function given(task: SheetResultTask): string {
  if (task.photo) return 'zdjęcie rozwiązania'
  if (task.answer_format === 'otwarte') {
    const answers = (task.answers ?? []).filter((answer) => answer)
    return answers.length ? answers.map((answer) => `$${answer}$`).join('; ') : 'brak'
  }
  return task.answer?.trim() ? task.answer.split('').join(', ') : 'brak'
}

function percent(part: number, whole: number): string {
  return `${Math.round((part / whole) * 100)}%`
}
</script>

<template>
  <div class="report" :style="{ '--exam': `var(--exam-${result.exam})` }">
    <h1 class="report__title">{{ sheetTitle(result) }}</h1>

    <SheetAnalysis :result="result" />

    <section class="report__card report__plan">
      <p v-if="slowest.length" class="report__hint">
        Najwięcej ponad plan:
        {{
          slowest
            .map(
              (task) =>
                `zad. ${taskNumber(task)} (+${formatTime(task.seconds - task.plan_seconds)})`,
            )
            .join(', ')
        }}.
      </p>
      <p class="report__hint">
        Plan to czas egzaminu rozłożony na zadania według punktów. Średnia to czas innych uczniów,
        gdy zadanie zrobiły co najmniej 3 osoby.
      </p>
    </section>

    <section v-for="group in groups" :key="group.title" class="report__card">
      <div class="report__head">
        <h2 class="report__name">{{ group.title }}</h2>
        <span class="report__points">
          {{ group.points }}/{{ group.max_points }} pkt ·
          {{ percent(group.points, group.max_points) }}
        </span>
      </div>
      <ul class="report__topics">
        <li v-for="topic in group.topics" :key="topic.name" class="report__topic">
          <span>{{ topic.name }}</span>
          <span class="report__bar" aria-hidden="true">
            <span
              class="report__used"
              :style="{ width: percent(topic.points, topic.max_points) }"
            />
          </span>
          <span class="report__points">{{ topic.points }}/{{ topic.max_points }}</span>
        </li>
      </ul>
    </section>

    <ol class="report__tasks">
      <li v-for="task in result.tasks" :key="task.task_id" class="report__card">
        <div class="report__head">
          <h2 class="report__name">Zadanie {{ taskNumber(task) }}</h2>
          <span
            class="report__points"
            :class="{
              'report__points--full': finalPoints(task) === task.max_points,
              'report__points--none': finalPoints(task) === 0,
            }"
          >
            {{ finalPoints(task) }}/{{ task.max_points }} pkt
          </span>
        </div>
        <p class="report__hint">{{ task.topic_name }}</p>
        <p v-if="task.answer_format === 'otwarte'" class="report__hint">{{ grades(task) }}</p>
        <p>
          {{ mine ? 'Twoja odpowiedź' : 'Odpowiedź ucznia' }}: <MathText :text="given(task)" />
          <template v-if="task.points < task.max_points">
            · poprawna: <MathText :text="keyText(task)" />
          </template>
        </p>

        <div class="report__times">
          <div class="report__bar" aria-hidden="true">
            <span class="report__used" :style="{ width: percent(task.seconds, scale) }" />
            <span class="report__mark" :style="{ left: percent(task.plan_seconds, scale) }" />
          </div>
          <p>
            <strong>{{ formatTime(task.seconds) }}</strong>
            · plan {{ formatTime(task.plan_seconds) }}
            <template v-if="task.average_seconds !== null">
              · średnio {{ formatTime(task.average_seconds) }}
            </template>
          </p>
        </div>

        <template v-if="savePoints && task.answer_format === 'otwarte'">
          <label class="report__grade">
            {{ mine ? 'Twoja ocena' : 'Ocena administratora' }}
            <select
              :value="ownPoints(task) ?? ''"
              :disabled="savingPoints === task.task_id"
              @change="setPoints(task, ($event.target as HTMLSelectElement).value)"
            >
              <option value="">Brak</option>
              <option v-for="value in task.max_points + 1" :key="value" :value="value - 1">
                {{ value - 1 }} pkt
              </option>
            </select>
          </label>
          <p v-if="pointsProblem === task.task_id" class="report__problem" role="alert">
            Nie udało się zapisać punktów. Spróbuj jeszcze raz.
          </p>
        </template>

        <slot name="task" :task="task" />
      </li>
    </ol>
  </div>
</template>

<style scoped>
.report__grade {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.9375rem;
  font-weight: 650;
}

.report__grade select {
  min-height: 2.75rem;
  padding: 0 0.75rem;
  border: 1px solid var(--hairline);
  border-radius: 0.6rem;
  background: var(--surface);
  color: var(--ink);
  font: inherit;
}

.report__problem {
  color: var(--danger);
  font-weight: 600;
}

/* Kolumny nie szersze niż ekran, żeby długi wzór w kluczu przewijał się w bok, a nie rozpychał
   całego wyniku na telefonie. */
.report {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1rem;
}

.report__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
}

.report__card {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.6rem;
  padding: clamp(1.25rem, 1rem + 1vw, 1.75rem);
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.report__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.report__tasks {
  display: grid;
  gap: 0.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.report__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
}

.report__name {
  font-size: 1.125rem;
  font-weight: 750;
}

.report__points {
  font-weight: 750;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.report__points--full {
  color: var(--correct);
}

.report__points--none {
  color: var(--danger);
}

.report__times {
  display: grid;
  gap: 0.35rem;
  font-variant-numeric: tabular-nums;
}

.report__topics {
  display: grid;
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

/* Na telefonie nazwa tematu nad paskiem, na szerszym ekranie w jednym wierszu. */
.report__topic {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.25rem 0.75rem;
  font-size: 0.9375rem;
}

.report__topic .report__bar {
  grid-column: 1 / -1;
  grid-row: 2;
}

@media (min-width: 40rem) {
  .report__topic {
    grid-template-columns: 12rem minmax(0, 1fr) 3rem;
  }

  .report__topic .report__bar {
    grid-column: auto;
    grid-row: auto;
  }

  .report__topic .report__points {
    text-align: right;
  }
}

/* Pasek to czas przy zadaniu, kreska to plan, w jednej skali dla całego arkusza. */
.report__bar {
  position: relative;
  height: 0.5rem;
  border-radius: 999px;
  background: var(--track);
}

.report__used {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--exam);
}

.report__mark {
  position: absolute;
  top: -0.25rem;
  width: 2px;
  height: 1rem;
  background: var(--ink);
}

/* Na wydruku sama analiza z tematami, bez listy zadań z przyciskami: wynik i wykresy na
   pierwszej stronie, tematy na drugiej. Bez siatki, bo przeglądarka ucina ją między stronami. */
@media print {
  .report__tasks,
  .report__plan {
    display: none;
  }

  .report {
    display: block;
  }

  .report__title {
    margin-bottom: 0.75rem;
    font-size: 1.5rem;
  }

  .report__card {
    margin-bottom: 0.75rem;
    break-inside: avoid;
  }
}
</style>

<style>
@media print {
  /* Jasne kolory także przy ciemnym motywie; :root dwa razy, żeby przebić reguły motywów. */
  :root:root[data-theme]:has(.report) {
    --ground: #fff;
    --surface: #fff;
    --ink: #101421;
    --ink-soft: #4a5270;
    --hairline: rgb(22 34 79 / 0.16);
    --track: rgb(22 34 79 / 0.14);
    --danger: #b42318;
    --line-1: #e0a61e;
    --map-outline: #7c8297;
    --exam-e8: #2a66d6;
    --exam-matura-podstawowa: #168344;
    --exam-matura-rozszerzona: #d42f23;
    --card-shadow: 0 0 0 1px var(--hairline);
    color-scheme: light;
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
  }
}
</style>
