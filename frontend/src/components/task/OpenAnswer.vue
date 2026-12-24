<script setup lang="ts">
import { computed, ref } from 'vue'
import AnswerInput from '@/components/task/AnswerInput.vue'
import PhotoAnswer from '@/components/task/PhotoAnswer.vue'
import type { Photo } from '@/photo'
import type { PracticeTask } from '@/practice'

// Zadanie otwarte: uczeń rozwiązuje w zeszycie albo na tablicy i raz wpisuje wynik końcowy albo
// wysyła zdjęcie całego rozwiązania. Wynik sprawdza program, zdjęcie ocenia AI. Dowód nie ma
// wyniku do wpisania. sent: odpowiedź poszła i nie da się jej zmienić.
const props = defineProps<{ task: PracticeTask; sent: boolean; correct?: boolean[] | null }>()

const emit = defineEmits<{
  done: [given: { answers: string[] } | { photo: Photo }]
  write: []
}>()

const results = computed(() => props.task.results ?? [])
const answers = ref(results.value.map(() => ''))
const readable = ref<(boolean | null)[]>(results.value.map(() => null))
const photo = ref<Photo | null>(null)

const ready = computed(
  () =>
    !props.sent &&
    (photo.value !== null ||
      (results.value.length > 0 && readable.value.every((ok) => ok === true))),
)

function label(index: number): string {
  const result = results.value[index]!
  if (result.part) return `Część ${result.part} (${result.points} pkt)`
  return result.label ?? 'Twój wynik'
}

function send() {
  if (photo.value) emit('done', { photo: photo.value })
  else emit('done', { answers: answers.value.map((answer) => answer.trim()) })
}

// Przycisk wysyłki stoi w rzędzie przycisków zadania, razem z „Zapytaj Konduktora”.
defineExpose({ ready, send })
</script>

<template>
  <div class="open-answer">
    <template v-if="results.length && !photo">
      <p class="open-answer__intro">
        Rozwiąż zadanie w zeszycie albo na tablicy i wpisz wynik końcowy. Masz jedną próbę.
      </p>
      <AnswerInput
        v-for="(result, index) in results"
        :key="index"
        v-model="answers[index]!"
        v-model:readable="readable[index]"
        :kind="result.kind"
        :exam="task.exam"
        :topic="task.topic"
        :label="label(index)"
        :disabled="sent"
        :correct="correct?.[index] ?? null"
      />
    </template>
    <p v-else-if="!results.length" class="open-answer__intro">
      To zadanie na dowodzenie. Rozwiąż je w zeszycie i wyślij zdjęcie albo opisz dowód na czacie.
      Dowód z tablicy oddasz przez „Zapytaj Konduktora”.
    </p>
    <PhotoAnswer
      v-model="photo"
      :disabled="sent"
      :proof="!results.length"
      chat
      @write="emit('write')"
    />
  </div>
</template>

<style scoped>
.open-answer {
  display: grid;
  gap: 1rem;
}

.open-answer__intro {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}
</style>
