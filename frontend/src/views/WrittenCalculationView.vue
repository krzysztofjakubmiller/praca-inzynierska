<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import DrillPage from '@/components/DrillPage.vue'
import {
  SECTIONS,
  drawCalculation,
  formatCalculation,
  isCorrect,
  solve,
  type Section,
} from '@/writtenCalculation'

const GROUPS = [...new Set(SECTIONS.map((section) => section.group))]

const section = ref<Section>(SECTIONS[0]!)
const calculation = ref(drawCalculation(section.value))
const answer = ref('')
const state = ref<'open' | 'wrong' | 'unreadable' | 'right' | 'shown'>('open')
const right = ref(0)
const finished = ref(0)

const input = useTemplateRef<HTMLInputElement>('input')

const closed = computed(() => state.value === 'right' || state.value === 'shown')
const divides = computed(() => section.value.group === 'Dzielenie')

// Przykład liczy się raz, także wtedy, gdy uczeń poprosił o wynik.
function finish(result: 'right' | 'shown') {
  state.value = result
  finished.value++
  if (result === 'right') right.value++
}

async function next() {
  calculation.value = drawCalculation(section.value)
  answer.value = ''
  state.value = 'open'
  await nextTick()
  input.value?.focus()
}

function choose(chosen: Section) {
  section.value = chosen
  next()
}

function submit() {
  if (closed.value) {
    next()
    return
  }
  const correct = isCorrect(calculation.value, answer.value)
  if (correct) finish('right')
  else state.value = correct === null ? 'unreadable' : 'wrong'
}
</script>

<template>
  <DrillPage
    title="Działania pisemne"
    lead="Wybierz rodzaj przykładów, policz pod kreską w zeszycie i wpisz wynik. Każdy przykład jest losowany."
  >
    <div class="written__groups">
      <div v-for="group in GROUPS" :key="group" role="group" :aria-label="group">
        <p class="written__group">{{ group }}</p>
        <div class="written__sections">
          <button
            v-for="item in SECTIONS.filter((item) => item.group === group)"
            :key="item.id"
            type="button"
            class="written__section"
            :aria-pressed="item.id === section.id"
            @click="choose(item)"
          >
            {{ item.title }}
          </button>
        </div>
      </div>
    </div>

    <div class="drill__card">
      <p class="drill__task">{{ formatCalculation(calculation) }}</p>
      <form class="drill__form" @submit.prevent="submit">
        <label>
          Twój wynik
          <input
            ref="input"
            v-model="answer"
            :inputmode="divides ? 'text' : 'decimal'"
            autocomplete="off"
            :readonly="closed"
            @input="state = 'open'"
          />
        </label>
        <button class="button" :disabled="!closed && !answer.trim()">
          {{ closed ? 'Następny przykład' : 'Sprawdź' }}
        </button>
        <button v-if="!closed" type="button" class="button button--quiet" @click="finish('shown')">
          Pokaż wynik
        </button>
      </form>
      <p v-if="divides && !closed" class="drill__score">
        Gdy cyfry się powtarzają, zapisz okres w nawiasie, np. 0,1666... to 0,1(6).
      </p>
      <p v-if="state === 'right'" class="drill__right" role="status">Dobrze!</p>
      <p v-else-if="state === 'shown'" role="status">Wynik: {{ solve(calculation) }}</p>
      <p v-else-if="state === 'wrong'" class="drill__wrong" role="status">
        Jeszcze nie. Sprawdź rachunek i popraw wynik.
      </p>
      <p v-else-if="state === 'unreadable'" class="drill__wrong" role="status">
        Wpisz samą liczbę, np. 12,5.
      </p>
      <p v-if="finished" class="drill__score">Samodzielnie: {{ right }} z {{ finished }}</p>
    </div>

    <p>
      Nie pamiętasz, jak ustawić liczby?
      <RouterLink
        :to="{
          name: 'theory-note',
          params: { exam: 'e8', topic: 'ulamki', note: 'dzialania-pisemne' },
        }"
        >Zajrzyj do notatki</RouterLink
      >.
    </p>
  </DrillPage>
</template>

<style scoped>
.written__groups {
  display: grid;
  gap: 0.9rem;
}

.written__group {
  margin-bottom: 0.4rem;
  color: var(--ink-soft);
  font-size: 0.85rem;
  font-weight: 650;
}

.written__sections {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.written__section {
  min-height: 2.75rem;
  padding: 0 1rem;
  border: 2px solid var(--hairline);
  border-radius: 999px;
  background: transparent;
  color: inherit;
  font: inherit;
  font-weight: 650;
  cursor: pointer;
}

.written__section:hover {
  border-color: var(--ink);
}

.written__section[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--ground);
}
</style>
