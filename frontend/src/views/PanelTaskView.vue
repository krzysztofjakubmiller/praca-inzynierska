<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import MatchingTable from '@/components/task/MatchingTable.vue'
import MathText from '@/components/task/MathText.vue'
import TrueFalseTable from '@/components/task/TrueFalseTable.vue'
import TaskFigure from '@/components/figures/TaskFigure.vue'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import { coordinatePlaneSpan, numberLineRange, type Figures } from '@/figures'
import {
  panelApi,
  type CkeSections,
  type ExamOptions,
  type ReviewStatus,
  type TaskDetails,
  type TaskUpdate,
  Rejected,
} from '@/panel/api'
import { ANSWER_FORMATS, STATUS_LABELS, formulaNote, taskNumber, useProblems } from '@/panel/format'
import '@/assets/panel.css'

const route = useRoute()
const router = useRouter()
const { problems, run } = useProblems()

const exams = ref<ExamOptions[]>([])
const task = ref<TaskDetails | null>(null)
// Kopia zadania edytowana w formularzu; task zostaje taki, jaki jest w bazie.
const form = ref<TaskDetails | null>(null)
const choices = ref<{ label: string; text: string }[]>([])
const figuresText = ref('')
const sectionsText = ref('')
const saved = ref(false)

const exam = computed(() => exams.value.find((exam) => exam.code === task.value?.exam))
const closed = computed(() => form.value?.answer_format !== 'otwarte')
const matching = computed(() => form.value?.answer_format === 'dobieranie')
const sourceName = computed(
  () => exam.value?.sources.find((source) => source.code === form.value?.source)?.name,
)
const topicName = computed(
  () => exam.value?.topics.find((topic) => topic.code === form.value?.topic)?.name,
)

// Podgląd odświeża się przy każdej zmianie pola; błędny JSON zostawia komunikat zamiast rysunków.
const parsedFigures = computed((): { figures: Figures | null; error: string | null } => {
  if (!figuresText.value.trim()) return { figures: null, error: null }
  try {
    return { figures: JSON.parse(figuresText.value), error: null }
  } catch {
    return { figures: null, error: 'Rysunki: niepoprawny JSON' }
  }
})
const NO_SECTIONS: CkeSections = {
  scoring: null,
  solutions: null,
  specific_difficulties: null,
  dyscalculia: null,
}
const parsedSections = computed((): { sections: CkeSections; error: string | null } => {
  if (!sectionsText.value.trim()) return { sections: NO_SECTIONS, error: null }
  try {
    return { sections: { ...NO_SECTIONS, ...JSON.parse(sectionsText.value) }, error: null }
  } catch {
    return { sections: NO_SECTIONS, error: 'Sekcje CKE: niepoprawny JSON' }
  }
})
// Podgląd rysunków liczy backend, bo wykresu ze wzoru przeglądarka nie narysuje bez punktów.
const previewFigures = ref<Figures | null>(null)
const figureProblems = ref<string[]>([])
watch(parsedFigures, async ({ figures }) => {
  if (!figures) {
    previewFigures.value = null
    figureProblems.value = []
    return
  }
  const text = figuresText.value
  const preview = await panelApi
    .previewFigures(figures)
    .catch((error: Rejected) => ({ figures: null, problems: error.problems }))
  // Przy szybkim pisaniu odpowiedź na starszy tekst może przyjść po nowszej.
  if (text !== figuresText.value) return
  previewFigures.value = preview.figures
  figureProblems.value = preview.problems
})
const allFigures = computed(() => Object.values(previewFigures.value ?? {}))
const range = computed(() => numberLineRange(allFigures.value))
const span = computed(() => coordinatePlaneSpan(allFigures.value))

// Każdy rysunek w osobnym wierszu, żeby przy kilku osiach w wariantach dało się je porównać.
function figuresToText(figures: Figures | null): string {
  if (!figures) return ''
  const lines = Object.entries(figures).map(
    ([place, figure]) => `  ${JSON.stringify(place)}: ${JSON.stringify(figure)}`,
  )
  return `{\n${lines.join(',\n')}\n}`
}

// Te same cztery sekcje co w pliku od Gemini, bez tych, których zadanie nie ma.
function sectionsToText({ scoring, solutions, specific_difficulties, dyscalculia }: CkeSections) {
  const sections = { scoring, solutions, specific_difficulties, dyscalculia }
  const present = Object.entries(sections).filter(([, value]) => value !== null)
  return present.length ? JSON.stringify(Object.fromEntries(present), null, 2) : ''
}

function fill(details: TaskDetails) {
  task.value = details
  form.value = { ...details }
  choices.value = Object.entries(details.choices ?? {}).map(([label, text]) => ({ label, text }))
  figuresText.value = figuresToText(details.figures)
  sectionsText.value = sectionsToText(details)
}

watch(
  () => route.params.id,
  (id) =>
    run(async () => {
      saved.value = false
      if (!exams.value.length) exams.value = await panelApi.options()
      fill(await panelApi.task(Number(id)))
    }),
  { immediate: true },
)

function toUpdate(edited: TaskDetails, status: ReviewStatus): TaskUpdate {
  const { figures, error } = parsedFigures.value
  if (error) throw new Rejected([error])
  if (parsedSections.value.error) throw new Rejected([parsedSections.value.error])
  return {
    topic: edited.topic,
    source: edited.source,
    year: edited.year,
    month: edited.month,
    number: edited.number,
    // Pusty input liczbowy daje pusty tekst, a backend oczekuje null.
    subnumber: edited.subnumber || null,
    max_points: edited.max_points,
    content: edited.content,
    has_figure: figures !== null,
    answer_format: edited.answer_format,
    choices: closed.value
      ? Object.fromEntries(choices.value.map((choice) => [choice.label.trim(), choice.text]))
      : null,
    connector: matching.value ? edited.connector?.trim() || null : null,
    figures,
    answer: edited.answer?.trim() || null,
    ...(closed.value ? NO_SECTIONS : parsedSections.value.sections),
    review_status: status,
  }
}

function save(status: ReviewStatus) {
  return run(async () => {
    fill(await panelApi.save(task.value!.id, toUpdate(form.value!, status)))
    saved.value = true
  })
}

async function goToNext(id: number) {
  const next = await panelApi.next(id)
  await router.push(next.id ? { name: 'panel-task', params: { id: next.id } } : { name: 'panel' })
}

function approveAndNext() {
  return run(async () => {
    const id = task.value!.id
    await panelApi.save(id, toUpdate(form.value!, 'sprawdzone'))
    await goToNext(id)
  })
}

function remove() {
  if (!window.confirm('Usunąć to zadanie z bazy?')) return
  return run(async () => {
    const id = task.value!.id
    await panelApi.remove(id)
    await goToNext(id)
  })
}
</script>

<template>
  <main class="panel">
    <PanelTabs />
    <header class="review__header">
      <template v-if="task && form">
        <!-- Opis z formularza, więc zmienia się na bieżąco przy poprawianiu źródła. -->
        <h1>{{ sourceName }} {{ form.year }}{{ formulaNote(form) }}, zadanie {{ taskNumber(form) }}</h1>
        <p class="review__subtitle">
          {{ topicName }} · id {{ task.id }}
          <span class="panel__status" :data-status="task.review_status">
            {{ STATUS_LABELS[task.review_status] }}
          </span>
          <RouterLink :to="{ name: 'panel-template', params: { id: task.id } }">
            Szablon wariantów
          </RouterLink>
        </p>
      </template>
    </header>

    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>
    <p v-else-if="saved" class="panel__notice">Zapisano.</p>

    <div v-if="task && form" class="review">
      <form class="panel__card" @submit.prevent="save(form.review_status)">
        <label>
          Temat
          <select v-model="form.topic">
            <option v-for="topic in exam?.topics" :key="topic.code" :value="topic.code">
              {{ topic.name }}
            </option>
          </select>
        </label>

        <div class="review__numbers">
          <label>
            Źródło
            <select v-model="form.source">
              <option v-for="source in exam?.sources" :key="source.code" :value="source.code">
                {{ source.name }}
              </option>
            </select>
          </label>
          <label>Rok <input v-model.number="form.year" type="number" required /></label>
          <label>
            Miesiąc
            <input v-model.number="form.month" type="number" min="1" max="12" required />
          </label>
          <label>Numer <input v-model.number="form.number" type="number" min="1" required /></label>
          <label>Podpunkt <input v-model.number="form.subnumber" type="number" min="1" /></label>
          <label>
            Punkty
            <input v-model.number="form.max_points" type="number" min="1" required />
          </label>
        </div>

        <label>Treść <textarea v-model="form.content" rows="9" spellcheck="false" /></label>
        <label>
          Rysunki (JSON)
          <textarea
            v-model="figuresText"
            rows="10"
            spellcheck="false"
            placeholder='{"content": {"type": "nieznany"}}'
          />
        </label>

        <label>
          Format odpowiedzi
          <select v-model="form.answer_format">
            <option v-for="(label, format) in ANSWER_FORMATS" :key="format" :value="format">
              {{ label }}
            </option>
          </select>
        </label>

        <fieldset v-if="closed" class="review__choices">
          <legend>Warianty</legend>
          <div v-for="(choice, index) in choices" :key="index" class="review__choice">
            <input v-model="choice.label" aria-label="Etykieta" class="review__label" />
            <input v-model="choice.text" aria-label="Treść wariantu" spellcheck="false" />
            <button
              type="button"
              class="icon-button"
              aria-label="Usuń wariant"
              @click="choices.splice(index, 1)"
            >
              ×
            </button>
          </div>
          <div>
            <button
              type="button"
              class="button button--quiet"
              @click="choices.push({ label: '', text: '' })"
            >
              Dodaj wariant
            </button>
          </div>
        </fieldset>

        <label v-if="matching">
          Tekst w środku tabeli
          <input
            v-model="form.connector"
            placeholder="np. i przecinają się w punkcie $P$ o współrzędnych"
            spellcheck="false"
          />
        </label>

        <label>
          Odpowiedź
          <input v-model="form.answer" placeholder="np. B, PFP, A2, $x=3$" spellcheck="false" />
        </label>

        <label v-if="!closed">
          Sekcje CKE (JSON)
          <textarea
            v-model="sectionsText"
            rows="10"
            spellcheck="false"
            placeholder='{"scoring": {"results": [{"expected": "$3$", "kind": "liczba"}], "rules": "..."}, "solutions": [], "specific_difficulties": null, "dyscalculia": null}'
          />
        </label>

        <div class="review__actions">
          <button type="button" class="button" @click="approveAndNext">Sprawdzone, następne</button>
          <button type="submit" class="button button--quiet">Zapisz</button>
          <button type="button" class="button button--quiet review__delete" @click="remove">
            Usuń
          </button>
        </div>

        <details v-if="task.ai_content && task.ai_content !== task.content">
          <summary>Pierwotny odczyt ({{ task.read_model ?? task.read_method }})</summary>
          <pre>{{ task.ai_content }}</pre>
        </details>
      </form>

      <section
        class="panel__card"
        aria-labelledby="preview-title"
        :style="{ '--figure-color': `var(--exam-${task.exam})` }"
      >
        <h2 id="preview-title">Podgląd</h2>
        <p class="review__meta">
          {{ sourceName }} {{ form.year }}{{ formulaNote(form) }}, zadanie {{ taskNumber(form) }} ({{ form.max_points }}
          pkt)
        </p>
        <MathText :text="form.content" />
        <p v-if="parsedFigures.error" class="review__figure">{{ parsedFigures.error }}</p>
        <p v-for="problem in figureProblems" :key="problem" class="review__figure">{{ problem }}</p>
        <TaskFigure
          v-if="previewFigures?.content"
          :figure="previewFigures.content"
          :range="range"
          :span="span"
        />
        <MatchingTable v-if="matching" :choices="choices" :connector="form.connector ?? ''" />
        <TrueFalseTable v-else-if="form.answer_format === 'prawda-falsz'" :choices="choices" />
        <ol v-else-if="closed" class="review__preview-choices">
          <li v-for="(choice, index) in choices" :key="index">
            <strong>{{ choice.label }}.</strong> <MathText :text="choice.text" />
            <TaskFigure
              v-if="previewFigures?.[choice.label]"
              :figure="previewFigures[choice.label]!"
              :range="range"
              :span="span"
            />
          </li>
        </ol>
        <p v-if="form.answer">Odpowiedź: <MathText :text="form.answer" /></p>
        <template v-if="!closed">
          <p v-if="parsedSections.error" class="review__figure">{{ parsedSections.error }}</p>
          <template v-else-if="parsedSections.sections.scoring">
            <h3>Wyniki dla programu</h3>
            <p v-if="!parsedSections.sections.scoring.results.length" class="review__meta">
              Brak, dowód ocenia AI.
            </p>
            <ul v-else class="review__scoring">
              <li v-for="(result, index) in parsedSections.sections.scoring.results" :key="index">
                <span class="review__meta">
                  {{ result.part ? `część ${result.part}, ${result.points} pkt · ` : ''
                  }}{{ result.label ? `${result.label} · ` : '' }}{{ result.kind }}:
                </span>
                <MathText :text="result.expected" />
              </li>
            </ul>
            <h3>Zasady oceniania (dla AI)</h3>
            <MathText :text="parsedSections.sections.scoring.rules" />
            <template v-if="parsedSections.sections.scoring.notes">
              <h3>Uwagi (dla AI)</h3>
              <MathText :text="parsedSections.sections.scoring.notes" />
            </template>
            <template v-for="solution in parsedSections.sections.solutions" :key="solution.name">
              <h3>{{ solution.name }} (dla AI)</h3>
              <MathText :text="solution.content" />
            </template>
            <template v-if="parsedSections.sections.specific_difficulties">
              <h3>Specyficzne trudności (dla AI, tylko przy tej opinii)</h3>
              <MathText :text="parsedSections.sections.specific_difficulties" />
            </template>
            <template v-if="parsedSections.sections.dyscalculia">
              <h3>Dyskalkulia (dla AI, tylko przy tej opinii)</h3>
              <MathText :text="parsedSections.sections.dyscalculia.rules ?? ''" />
              <MathText :text="parsedSections.sections.dyscalculia.notes ?? ''" />
            </template>
          </template>
          <p v-else class="review__figure">Brak zasad oceniania: zadanie nie trafia do ucznia.</p>
        </template>
      </section>
    </div>
  </main>
</template>

<style scoped>
.review__header {
  display: grid;
  justify-items: start;
  gap: 0.5rem;
}

.review__subtitle {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  color: var(--ink-soft);
  font-weight: 600;
}

.review {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr));
  align-items: start;
  gap: 1.5rem;
}

.review__numbers {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(6rem, 1fr));
  gap: 0.75rem;
}

.review__choices {
  display: grid;
  gap: 0.6rem;
  margin: 0;
  padding: 0.75rem 1rem 1rem;
  border: 1px solid var(--hairline);
  border-radius: 0.75rem;
}

.review__choices legend {
  padding-inline: 0.35rem;
  font-size: 0.9rem;
  font-weight: 600;
}

.review__choice {
  display: grid;
  grid-template-columns: 3.5rem 1fr auto;
  align-items: center;
  gap: 0.5rem;
}

.review__label {
  text-align: center;
}

.review__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.review__delete {
  margin-left: auto;
  border-color: var(--panel-danger);
  color: var(--panel-danger);
}

.review__delete:hover {
  background: var(--panel-danger);
  color: #fff;
}

.review__meta {
  color: var(--ink-soft);
  font-weight: 600;
}

.review__figure {
  padding: 1.5rem;
  border: 2px dashed var(--hairline);
  border-radius: 0.75rem;
  color: var(--ink-soft);
  text-align: center;
}

.review__preview-choices {
  display: grid;
  gap: 0.4rem;
  list-style: none;
  padding: 0;
}

.review__scoring {
  display: grid;
  gap: 0.4rem;
  padding-left: 1.25rem;
}
</style>
