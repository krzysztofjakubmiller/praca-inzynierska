<script setup lang="ts">
import { nextTick, onMounted, ref, useTemplateRef } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import StationIcon from '@/components/map/StationIcon.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import SheetReport from '@/components/sheet/SheetReport.vue'
import AiTutor from '@/components/task/AiTutor.vue'
import { RATINGS, rateSolution, Rejected, type Graded, type Rating } from '@/practice'
import {
  finalPoints,
  loadResult,
  saveManualPoints,
  sheetsPage,
  sheetTitle,
  taskNumber,
  type SheetResult,
  type SheetResultTask,
} from '@/sheets'

const props = defineProps<{ exam: string; id: string }>()

const router = useRouter()
const result = ref<SheetResult | null>(null)
const problem = ref('')
const offline = ref(false)
// Po ocenie trudności: kiedy zadanie wróci w powtórkach, według id zadania.
const scheduled = ref<Record<number, string>>({})
const rating = ref<number | null>(null)
const ratingProblem = ref<number | null>(null)
const tutorTask = ref<SheetResultTask | null>(null)
const tutor = useTemplateRef<InstanceType<typeof AiTutor>>('tutor')

function ratingName(value: string): string {
  return RATINGS.find((option) => option.rating === value)?.name ?? value
}

async function rate(task: SheetResultTask, value: Rating) {
  rating.value = task.task_id
  ratingProblem.value = null
  try {
    // Ocenę trudności dostaje tylko zadanie z odpowiedzią, więc ma rozwiązanie.
    const card = await rateSolution(task.solution_id!, value)
    task.rating = value
    scheduled.value[task.task_id] = card.after_exam
      ? 'Opanowane, nie wróci przed maturą.'
      : `Wróci w powtórkach ${new Date(card.due).toLocaleDateString('pl-PL')}.`
  } catch {
    ratingProblem.value = task.task_id
  } finally {
    rating.value = null
  }
}

// Zły wynik zadania otwartego i dowód ocenia Konduktor ze zdjęcia rozwiązania, jak w ćwiczeniach.
async function askTutor(task: SheetResultTask) {
  tutorTask.value = task
  await nextTick()
  tutor.value?.open()
}

function onGraded(graded: Graded) {
  tutorTask.value!.points = graded.points
}

// Uczeń wpisuje punkty po sprawdzeniu z kluczem, np. razem z korepetytorem. Pusta wartość
// przywraca punkty programu albo konduktora.
const savingPoints = ref<number | null>(null)
const pointsProblem = ref<number | null>(null)

async function setManualPoints(task: SheetResultTask, value: string) {
  savingPoints.value = task.task_id
  pointsProblem.value = null
  try {
    const saved = await saveManualPoints(
      result.value!.id,
      task.task_id,
      value ? Number(value) : null,
    )
    task.manual_points = saved.tasks.find((item) => item.task_id === task.task_id)!.manual_points
  } catch {
    pointsProblem.value = task.task_id
  } finally {
    savingPoints.value = null
  }
}

async function noBoard() {
  return null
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
  <div class="result">
    <header class="result__top app-bar">
      <RouterLink class="result__back" :to="sheetsPage(exam, result?.check ?? null)">
        <AppIcon name="chevron-left" class="result__chevron" />
        Arkusze
      </RouterLink>
    </header>

    <main class="result__main">
      <ServerProblem v-if="offline" @retry="load" />
      <p v-else-if="problem" class="result__problem" role="alert">{{ problem }}</p>

      <SheetReport v-else-if="result" :result="result" :mine="true">
        <template #task="{ task }">
          <p v-if="task.solution_id === null" class="result__hint">
            Bez odpowiedzi. Zadanie zostaje w ćwiczeniach jako nierobione.
          </p>
          <button
            v-else-if="task.answer_format === 'otwarte' && task.points < task.max_points"
            type="button"
            class="button button--quiet result__tutor"
            @click="askTutor(task)"
          >
            Wyślij rozwiązanie konduktorowi
          </button>

          <label class="result__manual">
            Punkty po sprawdzeniu
            <select
              :value="task.manual_points ?? ''"
              :disabled="savingPoints === task.task_id"
              @change="setManualPoints(task, ($event.target as HTMLSelectElement).value)"
            >
              <option value="">Bez zmian ({{ task.points }} pkt)</option>
              <option v-for="value in task.max_points + 1" :key="value" :value="value - 1">
                {{ value - 1 }} pkt
              </option>
            </select>
          </label>
          <p v-if="pointsProblem === task.task_id" class="result__problem" role="alert">
            Nie udało się zapisać punktów. Spróbuj jeszcze raz.
          </p>

          <fieldset v-if="task.solution_id !== null && !task.rating" class="result__rating">
            <legend class="result__hint">Do powtórek: jak trudne było to zadanie?</legend>
            <div class="result__ratings">
              <button
                v-for="option in RATINGS"
                :key="option.rating"
                type="button"
                class="button button--quiet result__rate"
                :disabled="
                  rating !== null ||
                  (option.rating === 'latwy' && finalPoints(task) < task.max_points)
                "
                @click="rate(task, option.rating)"
              >
                <StationIcon :difficulty="option.shape" :share="1" />
                {{ option.name }}
              </button>
            </div>
            <p v-if="ratingProblem === task.task_id" class="result__problem" role="alert">
              Nie udało się zapisać oceny. Spróbuj jeszcze raz.
            </p>
          </fieldset>
          <p v-else-if="task.rating" class="result__hint">
            {{ scheduled[task.task_id] ?? `W powtórkach jako: ${ratingName(task.rating)}.` }}
          </p>

          <RouterLink
            class="result__link"
            :to="{
              name: 'practice-task',
              params: { exam, topic: task.topic, taskId: task.task_id },
            }"
          >
            Zobacz zadanie
          </RouterLink>
        </template>
      </SheetReport>
    </main>

    <AiTutor
      v-if="tutorTask && result"
      :key="tutorTask.task_id"
      ref="tutor"
      :task-id="tutorTask.task_id"
      :checked="true"
      :about="`${tutorTask.topic_name} · ${sheetTitle(result)}, zad. ${taskNumber(tutorTask)}`"
      :board="noBoard"
      :grading="{
        solutionId: tutorTask.solution_id!,
        mode: 'arkusz',
        answers: tutorTask.answers ?? [],
      }"
      @graded="onGraded"
    />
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

.result__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.result__tutor {
  justify-self: start;
}

.result__manual {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.9375rem;
  font-weight: 650;
}

.result__manual select {
  min-height: 2.75rem;
  padding: 0 0.75rem;
  border: 1px solid var(--hairline);
  border-radius: 0.6rem;
  background: var(--surface);
  color: var(--ink);
  font: inherit;
}

.result__rating {
  margin: 0;
  padding: 0.75rem 0 0;
  border: 0;
  border-top: 1px solid var(--hairline);
}

.result__rating legend {
  margin-bottom: 0.5rem;
  padding: 0;
}

.result__ratings {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr));
  gap: 0.5rem;
}

.result__rate {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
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
