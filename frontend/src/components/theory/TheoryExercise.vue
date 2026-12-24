<script setup lang="ts">
import { computed, ref, useTemplateRef, watch } from 'vue'
import TaskFigure from '@/components/figures/TaskFigure.vue'
import AiTutor from '@/components/task/AiTutor.vue'
import AnswerInput from '@/components/task/AnswerInput.vue'
import MathText from '@/components/task/MathText.vue'
import PhotoAnswer from '@/components/task/PhotoAnswer.vue'
import TaskWhiteboard from '@/components/task/TaskWhiteboard.vue'
import { toBase64 } from '@/photo'
import { Rejected, type Picture } from '@/practice'
import { profile } from '@/profile'
import { checkExercise, type Exercise } from '@/theory'

// Zadanie przykładowe z notatki: wynik można sprawdzać wiele razy, kroki rozwiązania odsłania się
// po jednym, a Konduktor i tablica działają jak przy zadaniach z matur. Bez punktów i powtórek.
// Gość bez konta ma wszystko oprócz Konduktora, bo każda rozmowa z nim kosztuje.
const props = defineProps<{ exercise: Exercise; number: number; about: string }>()

const emit = defineEmits<{ done: [] }>()

// Klucz zadania to egzamin/temat/notatka/numer.
const [exam, topic] = props.exercise.key.split('/') as [string, string]

const answer = ref('')
const readable = ref<boolean | null>(null)
const solved = ref(props.exercise.answer)
const wrong = ref(false)
const busy = ref(false)
const problem = ref('')
const shownSteps = ref(0)

const whiteboard = useTemplateRef<InstanceType<typeof TaskWhiteboard>>('whiteboard')
const tutor = useTemplateRef<InstanceType<typeof AiTutor>>('tutor')

const name = computed(() => `${props.exercise.example ? 'Ćwiczenie' : 'Zadanie'} ${props.number}`)
const status = computed(() => {
  if (solved.value) return 'zrobione'
  return props.exercise.trap ? 'pułapka' : ''
})

// Poprawiany wynik nie jest jeszcze ani dobry, ani zły.
watch(answer, () => (wrong.value = false))

async function check() {
  if (!readable.value || busy.value) return
  busy.value = true
  problem.value = ''
  try {
    const result = await checkExercise(props.exercise.key, answer.value.trim())
    wrong.value = !result.correct
    if (result.correct) {
      solved.value = result.answer
      emit('done')
    }
  } catch (error) {
    problem.value =
      error instanceof Rejected ? error.problems.join(' ') : 'Nie udało się sprawdzić wyniku.'
  }
  busy.value = false
}

// Tablica idzie do Konduktora tylko wtedy, gdy coś się na niej zmieniło od ostatniego razu.
let boardSent: number | null = null
async function newBoard(): Promise<Picture | null> {
  const version = whiteboard.value?.version() ?? null
  if (version === null || version === boardSent) return null
  const image = await whiteboard.value!.image()
  if (!image) return null
  boardSent = version
  return { image: await toBase64(image), image_type: 'image/png' }
}
</script>

<template>
  <article class="theory-exercise" :class="{ 'theory-exercise--done': solved }">
    <p class="theory-exercise__head">
      <span class="theory-exercise__dot" />
      <span>
        {{ name }}<span v-if="status" :class="{ 'no-print': solved }"> · {{ status }}</span>
      </span>
    </p>
    <p class="theory-exercise__content"><MathText :text="exercise.content" /></p>
    <div class="theory-exercise__work">
      <TaskFigure v-if="exercise.figure" :figure="exercise.figure" />
      <div class="theory-exercise__space" />
    </div>

    <p v-if="solved" class="theory-exercise__result no-print">
      Dobrze: <MathText :text="solved" />
    </p>
    <template v-else>
      <TaskWhiteboard ref="whiteboard" :chat="!!profile" class="no-print" @ask="tutor?.open()">
        <template #task>
          <MathText :text="exercise.content" />
        </template>
        <template v-if="exercise.figure" #figure>
          <TaskFigure :figure="exercise.figure" quiet />
        </template>
      </TaskWhiteboard>
      <div class="theory-exercise__answer no-print">
        <AnswerInput
          v-model="answer"
          v-model:readable="readable"
          :kind="exercise.kind"
          :exam="exam"
          :topic="topic"
          label="Twój wynik"
          :correct="wrong ? false : null"
        />
        <p v-if="wrong" class="theory-exercise__wrong" role="status">
          Jeszcze nie. Popraw wynik albo odsłoń kolejny krok.
        </p>
        <p v-if="problem" class="theory-exercise__wrong" role="alert">{{ problem }}</p>
        <PhotoAnswer
          v-if="profile"
          :model-value="null"
          label="Albo wyślij zdjęcie rozwiązania, a Konduktor je sprawdzi"
          @update:model-value="(photo) => photo && tutor?.sendPhoto(photo)"
        />
      </div>
    </template>

    <div class="theory-exercise__buttons no-print">
      <button
        v-if="!solved"
        type="button"
        class="button"
        :disabled="!readable || busy"
        @click="check"
      >
        Sprawdź
      </button>
      <button
        v-if="shownSteps < exercise.steps.length"
        type="button"
        class="button button--quiet"
        @click="shownSteps++"
      >
        {{ shownSteps ? 'Następny krok' : 'Pokaż krok po kroku' }}
      </button>
      <button v-if="profile" type="button" class="button button--quiet" @click="tutor?.open()">
        Zapytaj Konduktora
      </button>
    </div>

    <ol v-if="shownSteps" class="theory-exercise__steps no-print">
      <li v-for="(step, index) in exercise.steps.slice(0, shownSteps)" :key="index">
        <MathText :text="step" />
      </li>
    </ol>

    <AiTutor
      v-if="profile"
      ref="tutor"
      class="no-print"
      :task-id="exercise.key"
      :checked="!!solved"
      :about="`${about} · ${name.toLowerCase()}`"
      :board="newBoard"
      :grading="null"
    />
  </article>
</template>

<style scoped>
.theory-exercise {
  display: grid;
  gap: 0.9rem;
  padding: var(--theory-pad);
  border: 2px solid var(--hairline);
  border-radius: var(--radius-small);
}

.theory-exercise__head {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  color: var(--ink-soft);
  font-size: 0.8rem;
  font-weight: 650;
}

.theory-exercise__dot {
  width: 1rem;
  height: 1rem;
  border: 3px solid var(--theory-line);
  border-radius: 50%;
  background: var(--surface);
}

.theory-exercise--done .theory-exercise__dot {
  background: var(--theory-line);
}

.theory-exercise__content {
  font-size: 1.15rem;
}

.theory-exercise__answer {
  display: grid;
  gap: 0.5rem;
}

.theory-exercise__result {
  color: var(--correct);
  font-weight: 700;
}

.theory-exercise__wrong {
  color: var(--danger);
  font-weight: 650;
}

.theory-exercise__buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.theory-exercise__steps {
  display: grid;
  gap: 0.5rem;
  margin: 0;
  padding-left: 1.3rem;
}

.theory-exercise__work {
  display: contents;
}

.theory-exercise__space {
  display: none;
}

/* Na kartce zamiast pól i przycisków jest kratka 5 mm na rozwiązanie (obok rysunku, jeśli
   zadanie go ma), a kroki są na końcu notatki. print-color-adjust, bo bez niego przeglądarka
   pomija tła przy druku. */
@media print {
  .no-print {
    display: none !important;
  }

  .theory-exercise {
    break-inside: avoid;
    gap: 0.4rem;
    padding: 0.5rem 0.75rem 0.75rem;
    border-width: 1px;
  }

  .theory-exercise__work {
    display: flex;
    gap: 4mm;
    --text-scale: 1.2;
  }

  .theory-exercise__work > * {
    width: 70mm;
  }

  .theory-exercise__space {
    display: block;
    flex: 1;
    min-height: 40mm;
    border: 1px solid #b5b5b5;
    background-image:
      linear-gradient(to right, #d4d4d4 1px, transparent 1px),
      linear-gradient(to bottom, #d4d4d4 1px, transparent 1px);
    background-size: 5mm 5mm;
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
  }
}
</style>
