<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { afterAnswer, nextFact, saveMisses, savedMisses } from '@/timesTable'

const misses = ref(savedMisses())
const fact = ref(nextFact(misses.value))
const answer = ref('')
const wrong = ref(false)
const right = ref(0)
const finished = ref(0)

const input = useTemplateRef<HTMLInputElement>('input')

const result = computed(() => fact.value.a * fact.value.b)

async function next() {
  fact.value = nextFact(misses.value, fact.value)
  answer.value = ''
  wrong.value = false
  await nextTick()
  input.value?.focus()
}

// Dobry wynik od razu daje następne działanie, a przy złym trzeba zobaczyć poprawny i iść dalej.
function check() {
  const correct = answer.value.trim() !== '' && Number(answer.value) === result.value
  misses.value = afterAnswer(misses.value, fact.value, correct)
  saveMisses(misses.value)
  finished.value++
  if (correct) {
    right.value++
    next()
  } else {
    wrong.value = true
  }
}

function giveUp() {
  answer.value = ''
  check()
}
</script>

<template>
  <div class="drill__card typing">
    <p class="drill__task typing__task">{{ fact.a }} · {{ fact.b }}</p>

    <form class="typing__form" @submit.prevent="wrong ? next() : check()">
      <label v-if="!wrong" class="typing__label">
        Twoja odpowiedź
        <input
          ref="input"
          v-model="answer"
          class="typing__input"
          inputmode="numeric"
          pattern="[0-9]*"
          maxlength="3"
          autocomplete="off"
          placeholder="Wpisz wynik"
        />
      </label>
      <div v-else class="typing__review" role="status">
        <p>Jeszcze się tego uczysz. To działanie wróci.</p>
        <p v-if="answer" class="typing__answer typing__answer--wrong">
          <AppIcon name="close" /><span>Twoja odpowiedź: {{ answer }}</span>
        </p>
        <p class="typing__answer typing__answer--right">
          <AppIcon name="check" /><span>Poprawna odpowiedź: {{ result }}</span>
        </p>
      </div>
      <div class="typing__buttons">
        <button v-if="!wrong" type="button" class="button button--quiet" @click="giveUp">
          Nie wiem
        </button>
        <button class="button" :disabled="!wrong && !answer.trim()">
          {{ wrong ? 'Dalej' : 'Odpowiedz' }}
        </button>
      </div>
    </form>

    <p v-if="finished" class="drill__score">Dobrze: {{ right }} z {{ finished }}</p>
  </div>
</template>

<style scoped>
.drill__card.typing {
  justify-items: stretch;
}

.typing__task {
  padding-block: 1.5rem;
  text-align: center;
}

.typing__form,
.typing__review {
  display: grid;
  gap: 0.75rem;
}

.typing__label {
  display: grid;
  gap: 0.35rem;
  color: var(--ink-soft);
  font-size: 0.85rem;
  font-weight: 650;
}

.typing__input {
  width: 100%;
  min-height: 3.25rem;
  padding: 0 1rem;
  border: 2px solid var(--ink);
  border-radius: 0.8rem;
  background: var(--surface);
  color: var(--ink);
  font: inherit;
  font-size: 1.25rem;
}

.typing__answer {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-height: 3.25rem;
  padding: 0 1rem;
  border: 2px solid currentColor;
  border-radius: 0.8rem;
  font-weight: 650;
}

.typing__answer--wrong {
  color: var(--danger);
}

.typing__answer--right {
  color: var(--correct);
}

.typing__buttons {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 0.5rem;
}
</style>
