<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import DrillPage from '@/components/DrillPage.vue'
import { afterAnswer, nextFact, saveMisses, savedMisses } from '@/timesTable'

const misses = ref(savedMisses())
const fact = ref(nextFact(misses.value))
const answer = ref('')
const wrong = ref(false)
const right = ref(0)
const finished = ref(0)

const input = useTemplateRef<HTMLInputElement>('input')

const toRepeat = computed(() => Object.keys(misses.value).sort())

async function next() {
  fact.value = nextFact(misses.value, fact.value)
  answer.value = ''
  wrong.value = false
  await nextTick()
  input.value?.focus()
}

// Dobry wynik od razu daje następną fiszkę, a przy złym trzeba zobaczyć poprawny i iść dalej.
function submit() {
  if (wrong.value) {
    next()
    return
  }
  const correct = Number(answer.value) === fact.value.a * fact.value.b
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
</script>

<template>
  <DrillPage
    title="Tabliczka mnożenia"
    lead="Wpisuj wyniki po kolei. Działania, w których się pomylisz, będą wracać częściej."
  >
    <div class="drill__card">
      <p class="drill__task">
        {{ fact.a }} · {{ fact.b }}<template v-if="wrong"> = {{ fact.a * fact.b }}</template>
      </p>
      <form class="drill__form" @submit.prevent="submit">
        <label>
          Twój wynik
          <input
            ref="input"
            v-model="answer"
            inputmode="numeric"
            pattern="[0-9]*"
            maxlength="3"
            autocomplete="off"
            :readonly="wrong"
          />
        </label>
        <button class="button" :disabled="!wrong && !answer.trim()">
          {{ wrong ? 'Dalej' : 'Sprawdź' }}
        </button>
      </form>
      <p v-if="wrong" class="drill__wrong" role="status">
        Zapamiętaj: {{ fact.a }} · {{ fact.b }} = {{ fact.a * fact.b }}. To działanie jeszcze wróci.
      </p>
      <p v-if="finished" class="drill__score">Dobrze: {{ right }} z {{ finished }}</p>
    </div>

    <p v-if="toRepeat.length" class="drill__score">Do powtórki: {{ toRepeat.join(', ') }}</p>
  </DrillPage>
</template>
