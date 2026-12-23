<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import DiagnosticSummary from '@/components/sheet/DiagnosticSummary.vue'
import SheetTask from '@/components/sheet/SheetTask.vue'
import { EXAMS, type Exam } from '@/config/exams'
import { PRODUCT_NAME } from '@/config/product'
import {
  checkDiagnostic,
  loadDiagnostic,
  savedDiagnostic,
  saveDiagnostic,
  type TopicResult,
} from '@/diagnostic'
import { TOPIC_MAPS } from '@/maps'
import { markSeen } from '@/news'
import { Rejected, type PracticeTask } from '@/practice'
import { profile, refreshProfile } from '@/profile'
import { emptyGiven, type SheetGiven } from '@/sheets'

const props = defineProps<{ exam: Exam['id'] }>()

const examInfo = computed(() => EXAMS.find((item) => item.id === props.exam)!)
const map = computed(() => TOPIC_MAPS.find((item) => item.examId === props.exam)!)

const tasks = ref<PracticeTask[]>([])
const answers = ref<string[]>(savedDiagnostic(props.exam).answers)
const results = ref<TopicResult[] | null>(null)
const given = ref<SheetGiven | null>(null)
const offline = ref(false)
const problem = ref('')
const busy = ref(false)

const current = computed(() => tasks.value[answers.value.length])

function openTask(answer = '') {
  given.value = current.value ? { ...emptyGiven(current.value), answer } : null
}

async function load() {
  offline.value = false
  problem.value = ''
  busy.value = true
  try {
    if (!tasks.value.length) tasks.value = await loadDiagnostic(props.exam)
    if (current.value) openTask()
    else {
      results.value = await checkDiagnostic(props.exam, answers.value)
      saveDiagnostic(props.exam, { answers: answers.value, finished: true })
    }
  } catch (error) {
    if (error instanceof Rejected) problem.value = error.problems.join(' ')
    else offline.value = true
  } finally {
    busy.value = false
  }
}

async function answer(value: string) {
  answers.value.push(value)
  // Kto raz skończył arkusz i robi go jeszcze raz, dalej ma go za zrobiony.
  const { finished } = savedDiagnostic(props.exam)
  saveDiagnostic(props.exam, { answers: answers.value, finished })
  window.scrollTo({ top: 0 })
  if (current.value) openTask()
  else await load()
}

function back() {
  const last = answers.value.pop()
  openTask(last)
}

function again() {
  answers.value = []
  results.value = null
  openTask()
  window.scrollTo({ top: 0 })
}

onMounted(() => {
  markSeen('diagnostic')
  // Od konta zależy tylko przycisk pod wynikiem, więc arkusz na nie nie czeka.
  if (!profile.value) refreshProfile().catch(() => {})
  load()
})
</script>

<template>
  <div class="diagnostic" :style="{ '--marker-fill': `var(--exam-${exam})` }">
    <header class="diagnostic__top app-bar">
      <RouterLink class="diagnostic__back" :to="profile ? `/${exam}` : { name: 'landing' }">
        <AppIcon name="chevron-left" class="diagnostic__chevron" />
        <StationMarker :shape="examInfo.solid" class="diagnostic__marker" />
        <span>{{ profile ? examInfo.name : PRODUCT_NAME }}</span>
      </RouterLink>
    </header>

    <main class="diagnostic__main">
      <h1 class="diagnostic__title">Arkusz diagnostyczny</h1>
      <ServerProblem v-if="offline" @retry="load" />
      <p v-else-if="problem" role="alert">{{ problem }}</p>
      <DiagnosticSummary
        v-else-if="results"
        :exam="exam"
        :map="map"
        :tasks="tasks"
        :answers="answers"
        :results="results"
        @again="again"
      />
      <template v-else-if="current && given">
        <p v-if="!answers.length" class="diagnostic__hint">
          {{ tasks.length }} krótkich zadań, około 15 minut, bez zegara. Jeśli czegoś nie umiesz,
          wybierz „Nie wiem”, zamiast zgadywać.
        </p>
        <div class="diagnostic__progress">
          <p>Zadanie {{ answers.length + 1 }} z {{ tasks.length }}</p>
          <progress :value="answers.length" :max="tasks.length" aria-hidden="true"></progress>
        </div>
        <SheetTask
          :key="current.id"
          class="diagnostic__task"
          v-model:given="given"
          :photo="null"
          :task="current"
          :checking="false"
          :busy="busy"
          :board-key="`diagnostyczny-${current.id}`"
        />
        <div class="diagnostic__actions">
          <button
            type="button"
            class="button"
            :disabled="!given.answer"
            @click="answer(given.answer)"
          >
            {{ answers.length + 1 === tasks.length ? 'Zobacz wynik' : 'Dalej' }}
          </button>
          <button type="button" class="button button--quiet" @click="answer('')">Nie wiem</button>
          <button
            v-if="answers.length"
            type="button"
            class="button button--quiet diagnostic__previous"
            @click="back"
          >
            Wstecz
          </button>
        </div>
      </template>
    </main>
  </div>
</template>

<style scoped>
.diagnostic {
  min-height: 100svh;
}

.diagnostic__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.diagnostic__back {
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

.diagnostic__back:hover {
  background: var(--hairline);
}

.diagnostic__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.diagnostic__marker {
  font-size: 1.1rem;
}

.diagnostic__main {
  display: grid;
  gap: 1.25rem;
  align-content: start;
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.diagnostic__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
}

.diagnostic__hint {
  max-width: 48ch;
  color: var(--ink-soft);
}

.diagnostic__progress {
  display: grid;
  gap: 0.4rem;
  font-weight: 650;
}

.diagnostic__progress progress {
  width: 100%;
  height: 0.4rem;
  border: 0;
  border-radius: 999px;
  overflow: hidden;
  background: var(--hairline);
  accent-color: var(--marker-fill);
}

.diagnostic__progress progress::-webkit-progress-bar {
  background: var(--hairline);
}

.diagnostic__progress progress::-webkit-progress-value {
  background: var(--marker-fill);
}

.diagnostic__progress progress::-moz-progress-bar {
  background: var(--marker-fill);
}

.diagnostic__task {
  padding: clamp(1rem, 0.75rem + 1vw, 1.75rem);
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.diagnostic__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.diagnostic__previous {
  margin-left: auto;
}

/* Na wąskim telefonie „Wstecz” spada do drugiego rzędu. Przyciski wypełniają wtedy całą
   szerokość, żeby nie zostawał sam przy prawej krawędzi. */
@media (max-width: 30rem) {
  .diagnostic__actions .button {
    flex: 1 1 auto;
    margin-left: 0;
  }
}
</style>
