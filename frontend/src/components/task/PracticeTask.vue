<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import TaskFigure from '@/components/figures/TaskFigure.vue'
import StationIcon from '@/components/map/StationIcon.vue'
import AiFeedback from '@/components/task/AiFeedback.vue'
import AiSolution from '@/components/task/AiSolution.vue'
import AiTutor from '@/components/task/AiTutor.vue'
import MatchingTable from '@/components/task/MatchingTable.vue'
import MathText from '@/components/task/MathText.vue'
import OpenAnswer from '@/components/task/OpenAnswer.vue'
import PhotoAnswer from '@/components/task/PhotoAnswer.vue'
import PhotoReread from '@/components/task/PhotoReread.vue'
import TrueFalseTable from '@/components/task/TrueFalseTable.vue'
import TaskWhiteboard from '@/components/task/TaskWhiteboard.vue'
import { coordinatePlaneSpan, numberLineRange } from '@/figures'
import { toBase64, type Photo } from '@/photo'
import {
  checkDemoTask,
  checkSolution,
  gradeChat,
  isShortContent,
  openResult,
  RATINGS,
  canRate,
  rateSolution,
  Rejected,
  sendPhotoAnswer,
  splitInstructions,
  taskNumber,
  taskSource,
  withChoice,
  withMatching,
  withTrueFalse,
  type ChatMessage,
  type Checked,
  type Graded,
  type Picture,
  type PracticeMode,
  type PracticeTask,
  type Rating,
} from '@/practice'

// Jedno zadanie od treści do oceny trudności. Strona z kolejnymi zadaniami podaje nowe zadanie
// z innym kluczem komponentu, więc stan zaczyna się od zera.
// demo: zadanie ze strony demo, sprawdzane bez konta, bez zapisu i bez oceny trudności.
const props = defineProps<{ task: PracticeTask; mode: PracticeMode; demo?: boolean }>()

const emit = defineEmits<{ checked: []; next: [] }>()

const choices = computed(() =>
  Object.entries(props.task.choices ?? {}).map(([label, text]) => ({ label, text })),
)
const contentParts = computed(() => splitInstructions(props.task.content))
const short = computed(() => isShortContent(props.task.content) && !props.task.figures?.content)
const figures = computed(() => Object.values(props.task.figures ?? {}))
const range = computed(() => numberLineRange(figures.value))
const span = computed(() => coordinatePlaneSpan(figures.value))

const format = computed(() => props.task.answer_format)
// Przy P/F i dwóch wyborach picked ma znak na każde miejsce, a spacja to brak wyboru.
const picked = ref(
  format.value === 'prawda-falsz'
    ? ' '.repeat(choices.value.length)
    : format.value === 'dwa-wybory'
      ? '  '
      : '',
)
const checked = ref<Checked | null>(null)
const rated = ref(false)
const afterExam = ref(false)
// Rozwiązanie pokazane bez odpowiedzi: 0 pkt i od razu „bardzo trudne”.
const gaveUp = ref(false)
const busy = ref(false)
const problems = ref<string[]>([])
const graded = ref<Graded | null>(null)
const answers = ref<string[]>([])
// Zmiana tablicy, którą Konduktor już widział, i ta, którą już ocenił; nowa kreska to nowa zmiana.
let boardSent: number | null = null
let boardGraded: number | null = null
const whiteboard = useTemplateRef<InstanceType<typeof TaskWhiteboard>>('whiteboard')
const tutor = useTemplateRef<InstanceType<typeof AiTutor>>('tutor')
const openAnswer = useTemplateRef<InstanceType<typeof OpenAnswer>>('openAnswer')
const outcome = useTemplateRef<HTMLElement>('outcome')

const isOpen = computed(() => format.value === 'otwarte')
const isProof = computed(() => isOpen.value && !props.task.results?.length)
const isFinal = computed(() => !!(checked.value?.photo || checked.value?.chat))
// Przy złym wyniku zadania otwartego i przy dowodzie zdjęcie albo tablica w czacie idą do
// oceny według zasad CKE, aż do oceny trudności. Ocenia się to samo rozwiązanie, więc zostaje
// najlepsza z ocen.
const grading = computed(() =>
  isOpen.value && !rated.value && !isFinal.value && (checked.value ? !correct.value : isProof.value)
    ? { solutionId: checked.value?.id ?? null, mode: props.mode, answers: answers.value }
    : null,
)

const complete = computed(() => {
  if (format.value === 'prawda-falsz' || format.value === 'dwa-wybory') {
    return !picked.value.includes(' ')
  }
  if (format.value === 'dobieranie') return /\D/.test(picked.value) && /\d/.test(picked.value)
  return picked.value !== ''
})
const correct = computed(() => checked.value?.points === checked.value?.max_points)

function pickTrueFalse(index: number, mark: 'P' | 'F') {
  picked.value = withTrueFalse(picked.value, choices.value.length, index, mark)
}

function pickChoice(label: string) {
  picked.value = withChoice(picked.value, format.value, label)
}

function pickMatching(label: string) {
  picked.value = withMatching(picked.value, label)
}

async function send(action: () => Promise<void>) {
  busy.value = true
  problems.value = []
  try {
    await action()
  } catch (error) {
    problems.value =
      error instanceof Rejected
        ? error.problems
        : ['Nie udało się połączyć z serwerem. Spróbuj jeszcze raz.']
  } finally {
    busy.value = false
  }
}

// Tablica idzie do Konduktora, gdy coś się na niej zmieniło od ostatniego razu. Idzie też wtedy,
// gdy może być oceniona, a tej wersji jeszcze nie oceniono: uczeń często pyta o tablicę przed
// wysłaniem wyniku, a po złym wyniku tablica bez zmian nie szła już do oceny i zostawało 0 pkt.
async function newBoard(): Promise<Picture | null> {
  const version = whiteboard.value?.version() ?? null
  if (version === null) return null
  const forGrading = grading.value !== null && version !== boardGraded
  if (version === boardSent && !forGrading) return null
  const image = await whiteboard.value!.image()
  if (!image) return null
  boardSent = version
  if (grading.value) boardGraded = version
  return { image: await toBase64(image), image_type: 'image/png' }
}

// Ocena AI zastępuje wynik z programu, a ocena trudności trafia już do ocenionego rozwiązania.
function onGraded(result: Graded) {
  graded.value = result
  checked.value = result
  emit('checked')
}

// Rozwiązanie opisane na czacie: zamiast wpisania wyniku albo, raz, po złym wyniku.
const canTell = computed(() => {
  if (props.demo || !isOpen.value) return false
  return checked.value ? grading.value !== null && !checked.value.told : !busy.value
})

async function tell(messages: ChatMessage[]) {
  const { task, mode } = props
  const reply = await gradeChat(task.id, mode, messages, checked.value?.id ?? null, task.variant)
  if (!('question' in reply)) onGraded(reply)
  return reply
}

// Wynik i ocena trudności pojawiają się pod odpowiedziami, a przy długim zadaniu ten dół karty
// jest już poza ekranem.
async function showOutcome() {
  await nextTick()
  outcome.value?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}

function check(given: { answer: string } | { answers: string[] } | { photo: Photo }) {
  if ('answers' in given) answers.value = given.answers
  return send(async () => {
    if ('photo' in given) {
      const { task, mode } = props
      onGraded(await sendPhotoAnswer(task.id, mode, given.photo.picture, task.variant))
      showOutcome()
      return
    }
    checked.value =
      props.demo && 'answer' in given
        ? await checkDemoTask(given.answer)
        : await checkSolution(props.task.id, props.mode, given, props.task.variant)
    emit('checked')
    showOutcome()
  })
}

function rate(rating: Rating) {
  return send(async () => {
    const scheduled = await rateSolution(checked.value!.id, rating)
    rated.value = true
    afterExam.value = scheduled.after_exam
    if (!scheduled.after_exam) emit('next')
  })
}

function giveUp() {
  return send(async () => {
    const result = await checkSolution(props.task.id, props.mode, { gave_up: true }, props.task.variant)
    await rateSolution(result.id, 'bardzo-trudny')
    rated.value = true
    gaveUp.value = true
    checked.value = result
    emit('checked')
    showOutcome()
  })
}

// Po sprawdzeniu dobra odpowiedź jest zielona, a zła zaznaczona przez ucznia czerwona.
function resultOf(label: string): 'correct' | 'wrong' | '' {
  if (!checked.value) return ''
  if (checked.value.answer.includes(label)) return 'correct'
  return picked.value.includes(label) ? 'wrong' : ''
}

// Klucz po sprawdzeniu w czytelnej postaci: „P, F” zamiast „PF”, „B, D” zamiast „BD”.
const keyText = computed(() => {
  const answer = checked.value?.answer ?? ''
  return format.value === 'prawda-falsz' || format.value === 'dwa-wybory'
    ? answer.split('').join(', ')
    : answer
})
</script>

<template>
  <article class="practice-task" :style="{ '--figure-color': `var(--exam-${task.exam})` }">
    <div class="practice-task__card">
      <p class="practice-task__meta">
        {{ task.topic_name }} ·
        <template v-if="task.number_in_topic">
          {{ taskNumber(task.topic_number, task.number_in_topic) }} ·
        </template>
        {{ taskSource(task) }} ·
        <template v-if="task.variant">
          <span class="practice-task__variant" title="To samo zadanie z innymi liczbami">
            wariant
          </span>
          ·
        </template>
        {{ task.max_points }} pkt
      </p>

      <div class="practice-task__content" :class="{ 'practice-task__content--short': short }">
        <MathText
          v-for="(part, index) in contentParts"
          :key="index"
          :text="part.text"
          :class="{ 'practice-task__instruction': part.instruction }"
        />
      </div>
      <TaskFigure
        v-if="task.figures?.content"
        :figure="task.figures.content"
        :range="range"
        :span="span"
      />
      <!-- Na tablicy rysunek leży na samej tablicy, więc w treści zostaje sam tekst. -->
      <TaskWhiteboard ref="whiteboard" :chat="!demo" @ask="tutor?.open()">
        <template #task>
          <MathText :text="task.content" />
        </template>
        <template v-if="task.figures?.content" #figure>
          <TaskFigure :figure="task.figures.content" :range="range" :span="span" quiet />
        </template>
      </TaskWhiteboard>

      <div
        v-if="format === 'wielokrotny-wybor' || format === 'dwa-wybory'"
        class="practice-task__choices"
        :class="{ 'practice-task__choices--pairs': format === 'dwa-wybory' }"
      >
        <button
          v-for="choice in choices"
          :key="choice.label"
          type="button"
          class="practice-task__choice"
          :class="`practice-task__choice--${resultOf(choice.label)}`"
          :aria-pressed="picked.includes(choice.label)"
          :disabled="checked !== null"
          @click="pickChoice(choice.label)"
        >
          <strong class="practice-task__label">{{ choice.label }}.</strong>
          <span class="practice-task__choice-body">
            <MathText :text="choice.text" />
            <TaskFigure
              v-if="task.figures?.[choice.label]"
              :figure="task.figures[choice.label]!"
              :range="range"
              :span="span"
            />
          </span>
          <span v-if="resultOf(choice.label)" class="practice-task__sign" aria-hidden="true">
            {{ resultOf(choice.label) === 'correct' ? '✓' : '✗' }}
          </span>
        </button>
      </div>
      <TrueFalseTable
        v-else-if="format === 'prawda-falsz'"
        :choices="choices"
        :picked="picked"
        :answer="checked?.answer"
        @pick="pickTrueFalse"
      />
      <MatchingTable
        v-else-if="format === 'dobieranie'"
        :choices="choices"
        :connector="task.connector ?? ''"
        :picked="picked"
        :answer="checked?.answer"
        @pick="pickMatching"
      />
      <OpenAnswer
        v-else
        ref="openAnswer"
        :task="task"
        :sent="busy || checked !== null"
        :correct="checked?.correct ?? null"
        @done="check"
        @write="tutor?.startAnswer()"
      />

      <div v-if="!checked" class="practice-task__actions">
        <button
          v-if="!isOpen"
          type="button"
          class="button"
          :disabled="!complete || busy"
          @click="check({ answer: picked })"
        >
          Sprawdź
        </button>
        <button
          v-else
          type="button"
          class="button"
          :disabled="!openAnswer?.ready || busy"
          @click="openAnswer?.send()"
        >
          {{ busy ? 'Sprawdzam' : 'Wyślij odpowiedź' }}
        </button>
        <button
          v-if="!demo"
          type="button"
          class="button button--quiet"
          @click="tutor?.open()"
        >
          Zapytaj Konduktora
        </button>
        <button
          v-if="!demo"
          type="button"
          class="button button--quiet"
          :disabled="busy"
          @click="giveUp"
        >
          Pokaż rozwiązanie
        </button>
        <slot name="actions" />
      </div>

      <div v-else ref="outcome" class="practice-task__outcome">
        <p
          class="practice-task__result"
          :class="correct ? 'practice-task__result--right' : 'practice-task__result--wrong'"
          role="status"
        >
          <template v-if="gaveUp">
            Bez odpowiedzi, 0 pkt. Zadanie wraca w powtórkach jako bardzo trudne.
          </template>
          <template v-else-if="isOpen">
            {{ openResult(checked.points, checked.max_points)
            }}<template v-if="!correct && !isProof"
              >. Poprawny wynik: <MathText :text="checked.answer"
            /></template>
          </template>
          <template v-else-if="correct">Dobrze</template>
          <template v-else>Źle. Poprawna odpowiedź: {{ keyText }}</template>
        </p>
        <p v-if="graded" class="scroll-wide">Konduktor: <MathText :text="graded.explanation" /></p>
        <PhotoReread
          v-if="graded?.can_reread && !correct"
          :task-id="task.id"
          :solution-id="graded.id"
          @graded="onGraded"
        />
        <template v-if="grading && !demo">
          <PhotoAnswer
            :model-value="null"
            label="Pokaż Konduktorowi rozwiązanie, a dostaniesz punkty za to, co jest dobrze"
            :chat="canTell"
            @write="tutor?.startAnswer()"
            @update:model-value="(photo) => photo && tutor?.sendPhoto(photo)"
          />
          <p class="practice-task__hint">
            Rozwiązanie jest na tablicy?
            <button type="button" class="practice-task__link" @click="tutor?.open()">
              Zapytaj o nie Konduktora</button
            >, a też je oceni.
          </p>
        </template>
        <button
          v-if="!demo"
          type="button"
          class="button button--quiet practice-task__explain"
          @click="tutor?.open()"
        >
          Zapytaj Konduktora
        </button>

        <button
          v-if="gaveUp"
          type="button"
          class="button practice-task__next"
          @click="emit('next')"
        >
          Dalej
        </button>
        <template v-else-if="afterExam">
          <p class="practice-task__after-exam" role="status">
            Opanowane. To zadanie nie wróci już przed egzaminem.
          </p>
          <button type="button" class="button practice-task__next" @click="emit('next')">
            Dalej
          </button>
        </template>
        <fieldset v-else-if="!demo" class="practice-task__rating">
          <legend class="practice-task__question">Jak trudne było to zadanie?</legend>
          <p class="practice-task__hint">Wybierz, a od razu przejdziesz do następnego.</p>
          <div class="practice-task__ratings">
            <!-- Oceny za łatwe jak na te punkty są wyszarzone zamiast znikać, żeby siatka 2 × 2 się
                 nie rozjeżdżała. -->
            <button
              v-for="option in RATINGS"
              :key="option.rating"
              type="button"
              class="button button--quiet practice-task__rate"
              :disabled="busy || rated || !canRate(option.rating, checked.points, checked.max_points)"
              @click="rate(option.rating)"
            >
              <StationIcon :difficulty="option.shape" :share="1" />
              {{ option.name }}
            </button>
          </div>
        </fieldset>
      </div>

      <p v-for="problem in problems" :key="problem" class="practice-task__problem" role="alert">
        {{ problem }}
      </p>
    </div>

    <template v-if="graded">
      <details class="practice-task__reading scroll-wide">
        <summary>Tak AI odczytało twoje rozwiązanie</summary>
        <MathText :text="graded.reading" />
      </details>
      <AiFeedback :request-id="graded.request_id" about="ocena" />
    </template>

    <AiSolution
      v-if="checked && !demo"
      class="practice-task__solution"
      :autostart="gaveUp"
      :task-id="task.id"
      :variant="task.variant"
    />

    <!-- Przed sprawdzeniem AI tylko podpowiada, po sprawdzeniu może wyjaśnić wszystko. -->
    <AiTutor
      v-if="!demo"
      ref="tutor"
      :task-id="task.id"
      :checked="checked !== null"
      :about="`${task.topic_name} · ${taskSource(task)}`"
      :board="newBoard"
      :grading="grading"
      :grade-chat="canTell ? tell : null"
      :variant="task.variant"
      :card="task.exam !== 'e8'"
      notes
      @graded="onGraded"
    />
  </article>
</template>

<style scoped>
/* Kolumny minmax(0, 1fr): szeroki wzór albo tabela przewija się w swoim pudełku, zamiast
   rozpychać kartę poza ekran telefonu. */
.practice-task {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.25rem;
}

/* Zadanie, odpowiedź i przyciski na jednej karcie, jak na wizytówce. */
.practice-task__card {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.5rem;
  padding: clamp(1.25rem, 0.9rem + 1.8vw, 2.5rem);
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

/* Przycisk, czekanie i gotowe rozwiązanie na jednej karcie, więc nic nie przeskakuje. */
.practice-task__solution {
  padding: clamp(1.25rem, 0.9rem + 1.8vw, 2.5rem);
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.practice-task__meta {
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-weight: 650;
}

.practice-task__variant {
  color: var(--figure-color);
  font-weight: 800;
}

.practice-task__content {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.75rem;
  font-size: clamp(1.125rem, 1.05rem + 0.3vw, 1.25rem);
  line-height: 1.55;
}

/* Krótkie polecenie stoi dużym, mocnym krojem jak „Oblicz log₂ 32 + log₃ 9” na wizytówce. */
.practice-task__content--short {
  font-size: clamp(1.5rem, 1.1rem + 1.8vw, 2.25rem);
  font-weight: 650;
  letter-spacing: -0.01em;
  line-height: 1.3;
}

/* Formułka CKE jest dla ucznia tłem, a nie treścią zadania. */
.practice-task__instruction {
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-weight: 600;
  letter-spacing: 0;
  line-height: 1.45;
}

.practice-task__choices {
  display: grid;
  gap: 0.6rem;
}

/* A i B w pierwszym wierszu, C i D w drugim: każdy wiersz to wybór do jednego zdania. */
.practice-task__choices--pairs {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

/* Kafelek z pary ma pół szerokości, więc znak wyniku stoi pod literą, a nie zabiera tekstowi
   trzeciej kolumny. */
.practice-task__choices--pairs .practice-task__choice {
  grid-template-columns: 1.75rem minmax(0, 1fr);
}

.practice-task__choices--pairs .practice-task__sign {
  grid-column: 1;
}

/* Na wąskim telefonie litera stoi nad odpowiedzią, bo obok niej nie mieściły się dłuższe słowa. */
@media (max-width: 26rem) {
  .practice-task__choices--pairs .practice-task__choice {
    grid-template-columns: minmax(0, 1fr);
    align-content: start;
    gap: 0.25rem;
    padding-inline: 0.5rem;
    font-size: 1rem;
  }
}

/* Odpowiedzi w tym samym kształcie co pole wyniku: tło strony, a wybrana z obwódką tuszem. */
.practice-task__choice {
  display: grid;
  grid-template-columns: 1.75rem minmax(0, 1fr) auto;
  align-items: start;
  gap: 0.6rem;
  min-height: 3.25rem;
  padding: 0.8rem 1rem;
  border: 2px solid transparent;
  border-radius: 0.8rem;
  background: var(--ground);
  color: var(--ink);
  font: inherit;
  font-size: 1.125rem;
  text-align: left;
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    background-color 0.15s ease;
}

.practice-task__choice:hover:enabled:not([aria-pressed='true']) {
  border-color: var(--ink-soft);
}

.practice-task__choice[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--surface);
}

.practice-task__choice:disabled {
  cursor: default;
}

/* Kolor nie jest jedynym sygnałem: obok stoi znak ✓ albo ✗, a wynik mówi też tekst pod spodem. */
.practice-task__choice.practice-task__choice--correct,
.practice-task__choice.practice-task__choice--wrong {
  --result: var(--correct);

  border-color: var(--result);
  outline: 2px solid var(--result);
  outline-offset: -4px;
}

.practice-task__choice.practice-task__choice--wrong {
  --result: var(--danger);
}

.practice-task__sign {
  display: grid;
  place-items: center;
  width: 1.75rem;
  height: 1.75rem;
  border-radius: 999px;
  background: var(--result);
  color: var(--surface);
  font-weight: 800;
}

.practice-task__choice-body {
  display: grid;
  gap: 0.5rem;
  min-width: 0;
}

.practice-task__label {
  font-weight: 800;
}

.practice-task__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.6rem;
}

.practice-task__outcome {
  display: grid;
  justify-items: start;
  gap: 1rem;
  /* Przewinięcie do wyniku zostawia nad nim trochę zadania. */
  scroll-margin-block: 1.5rem;
}

.practice-task__result {
  font-size: clamp(1.25rem, 1.1rem + 0.6vw, 1.5rem);
  font-weight: 750;
  line-height: 1.3;
}

.practice-task__result--right {
  color: var(--correct);
}

.practice-task__result--wrong {
  color: var(--danger);
}

.practice-task__problem {
  color: var(--danger);
  font-weight: 600;
}

.practice-task__after-exam {
  font-weight: 650;
}

.practice-task__reading {
  color: var(--ink-soft);
}

.practice-task__reading summary {
  cursor: pointer;
}

.practice-task__rating {
  justify-self: stretch;
  margin: 0;
  padding: 1.25rem 0 0;
  border: 0;
  border-top: 1px solid var(--hairline);
}

.practice-task__question {
  float: left;
  width: 100%;
  padding: 0;
  font-weight: 700;
}

.practice-task__link {
  padding: 0;
  border: 0;
  background: none;
  color: var(--ink);
  font: inherit;
  font-weight: 600;
  text-decoration: underline;
  cursor: pointer;
}

.practice-task__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.practice-task__rating .practice-task__hint {
  margin-block: 0.25rem 0.75rem;
}

.practice-task__ratings {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.5rem;
}

/* Na wąskim telefonie „Bardzo trudne” nie mieści się w połowie karty, więc napis może zejść
   do drugiej linii zamiast wychodzić poza przycisk. */
.practice-task__rate {
  justify-content: flex-start;
  min-width: 0;
  padding-inline: 0.875rem;
  font-size: 1rem;
  line-height: 1.2;
  text-align: start;
  white-space: normal;
}
</style>
