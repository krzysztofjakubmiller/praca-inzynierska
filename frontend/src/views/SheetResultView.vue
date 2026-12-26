<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import StationIcon from '@/components/map/StationIcon.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import SheetReport from '@/components/sheet/SheetReport.vue'
import AiTutor from '@/components/task/AiTutor.vue'
import MathText from '@/components/task/MathText.vue'
import PhotoReread from '@/components/task/PhotoReread.vue'
import {
  RATINGS,
  canRate,
  gradeChat,
  rateSolution,
  Rejected,
  type ChatMessage,
  type Graded,
  type Rating,
} from '@/practice'
import {
  finalPoints,
  loadResult,
  saveStudentPoints,
  sheetTitle,
  taskNumber,
  type SheetResult,
  type SheetResultTask,
} from '@/sheets'
import { TASK_FORMS, plural } from '@/utils/plural'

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

const comingBack = computed(
  () =>
    result.value?.tasks.filter(
      (task) => task.in_reviews || (task.rating && finalPoints(task) < task.max_points),
    ).length ?? 0,
)

// Ocena Konduktora mogła dołożyć zadanie do powtórek albo je z nich zdjąć.
async function refreshReviews() {
  try {
    const fresh = await loadResult(Number(props.id))
    for (const task of result.value!.tasks) {
      task.in_reviews = fresh.tasks.find((item) => item.task_id === task.task_id)!.in_reviews
    }
  } catch {
    // Zdanie o powtórkach poprawi się przy następnym wejściu.
  }
}

async function rate(task: SheetResultTask, value: Rating) {
  rating.value = task.task_id
  ratingProblem.value = null
  try {
    // Ocenę trudności dostaje tylko zadanie z odpowiedzią, więc ma rozwiązanie.
    const card = await rateSolution(task.solution_id!, value)
    task.rating = value
    task.in_reviews = false
    scheduled.value[task.task_id] = card.after_exam
      ? 'Opanowane, nie wróci przed egzaminem.'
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
  tutorTask.value!.tutor_graded = true
  refreshReviews()
}

async function tell(messages: ChatMessage[]) {
  const { task_id, solution_id, variant } = tutorTask.value!
  const reply = await gradeChat(task_id, 'arkusz', messages, solution_id, variant)
  if (!('question' in reply)) {
    onGraded(reply)
    tutorTask.value!.told = true
  }
  return reply
}

// Wyjaśnienie po ponownym odczytaniu zdjęcia, według id zadania.
const reread = ref<Record<number, string>>({})

function onReread(task: SheetResultTask, graded: Graded) {
  task.points = graded.points
  task.can_reread = false
  reread.value[task.task_id] = graded.explanation
  refreshReviews()
}

// Uczeń sam ocenia zadania otwarte po sprawdzeniu z kluczem. Gdy powstanie widok korepetytora,
// wystarczy nie przekazywać tej funkcji do raportu.
function saveOwnPoints(taskId: number, points: number | null) {
  return saveStudentPoints(result.value!.id, taskId, points)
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
      <RouterLink class="result__back" :to="{ name: 'solved-sheets', params: { exam } }">
        <AppIcon name="chevron-left" class="result__chevron" />
        Rozwiązane arkusze
      </RouterLink>
    </header>

    <main class="result__main">
      <ServerProblem v-if="offline" @retry="load" />
      <p v-else-if="problem" class="result__problem" role="alert">{{ problem }}</p>

      <SheetReport v-else-if="result" :result="result" :mine="true" :save-points="saveOwnPoints">
        <template #summary>
          <p v-if="comingBack" class="result__hint result__reviews" role="status">
            {{ comingBack }} {{ plural(comingBack, TASK_FORMS) }} bez pełnych punktów
            {{ plural(comingBack, ['wróci', 'wrócą', 'wróci']) }} w powtórkach.
          </p>
        </template>
        <template #task="{ task }">
          <p v-if="task.solution_id === null" class="result__hint">
            Bez odpowiedzi. Zadanie zostaje w ćwiczeniach jako nierobione{{
              task.in_reviews ? ' i wróci w powtórkach' : ''
            }}.
          </p>
          <button
            v-else-if="
              task.answer_format === 'otwarte' &&
              !task.photo &&
              !task.chat &&
              task.points < task.max_points
            "
            type="button"
            class="button button--quiet result__tutor"
            @click="askTutor(task)"
          >
            Wyślij rozwiązanie Konduktorowi
          </button>
          <PhotoReread
            v-if="task.can_reread && task.points < task.max_points"
            :task-id="task.task_id"
            :solution-id="task.solution_id!"
            @graded="(graded) => onReread(task, graded)"
          />
          <p v-if="reread[task.task_id]" class="scroll-wide" role="status">
            Konduktor: <MathText :text="reread[task.task_id]!" />
          </p>

          <fieldset v-if="task.solution_id !== null && !task.rating" class="result__rating">
            <legend class="result__hint">
              {{
                task.in_reviews
                  ? 'Wróci w powtórkach jako trudne. Możesz ocenić inaczej:'
                  : 'Do powtórek: jak trudne było to zadanie?'
              }}
            </legend>
            <div class="result__ratings">
              <button
                v-for="option in RATINGS"
                :key="option.rating"
                type="button"
                class="button button--quiet result__rate"
                :disabled="
                  rating !== null || !canRate(option.rating, finalPoints(task), task.max_points)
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
            :to="{ name: 'sheet-result-task', params: { exam, id, taskId: task.task_id } }"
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
      :variant="tutorTask.variant"
      :checked="true"
      :about="`${tutorTask.topic_name} · ${sheetTitle(result)}, zad. ${taskNumber(tutorTask)}`"
      :grading="{
        solutionId: tutorTask.solution_id!,
        mode: 'arkusz',
        answers: tutorTask.answers ?? [],
      }"
      :grade-chat="tutorTask.told ? null : tell"
      :card="exam !== 'e8'"
      notes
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
  padding-inline: 0.25em;
  font-size: 0.9375rem;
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

@media print {
  .result {
    min-height: 0;
  }

  .result__top {
    display: none;
  }

  .result__main {
    display: block;
    max-width: none;
    padding: 0;
  }
}
</style>
