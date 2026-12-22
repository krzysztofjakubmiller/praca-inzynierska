<script setup lang="ts">
import { computed } from 'vue'
import DiagnosticRing from '@/components/sheet/DiagnosticRing.vue'
import DiagnosticRoute from '@/components/sheet/DiagnosticRoute.vue'
import type { Exam } from '@/config/exams'
import { EXAM_POINTS, firstStop, pointsToGain, topicName, type TopicResult } from '@/diagnostic'
import type { TopicMap } from '@/maps/types'
import type { PracticeTask } from '@/practice'
import { profile } from '@/profile'

const props = defineProps<{
  exam: Exam['id']
  map: TopicMap
  tasks: PracticeTask[]
  answers: string[]
  results: TopicResult[]
}>()

defineEmits<{ again: [] }>()

const count = (result: TopicResult['result']) =>
  props.results.filter((item) => item.result === result).length
const gain = computed(() => pointsToGain(props.results))
const start = computed(() => firstStop(props.results))

const next = computed(() => {
  if (!profile.value) return { label: 'Załóż konto', to: { name: 'register' } }
  if (!profile.value.exams.includes(props.exam)) {
    return { label: 'Odbierz bilet', to: { name: 'payment' } }
  }
  if (!start.value) {
    return { label: 'Arkusze CKE', to: { name: 'sheets', params: { exam: props.exam } } }
  }
  return {
    label: `Zacznij: ${topicName(props.map, start.value)}`,
    to: { name: 'practice-topic', params: { exam: props.exam, topic: start.value } },
  }
})
</script>

<template>
  <div class="diagnostic-summary">
    <section
      class="diagnostic-summary__hero"
      :aria-label="`Wynik: ${count('dobrze')} z ${results.length}`"
    >
      <DiagnosticRing :results="results" />
      <div class="diagnostic-summary__side">
        <template v-if="gain">
          <p class="diagnostic-summary__gain">+{{ gain }} pkt</p>
          <p>
            tyle z {{ EXAM_POINTS[exam] }} punktów na egzaminie dają tematy, które dziś nie wyszły
          </p>
        </template>
        <template v-else>
          <p class="diagnostic-summary__gain">Komplet!</p>
          <p>Teraz sprawdź się na całym arkuszu CKE</p>
        </template>
        <ul class="diagnostic-summary__legend">
          <li class="diagnostic-summary__key--good">{{ count('dobrze') }} dobrze</li>
          <li class="diagnostic-summary__key--bad">{{ count('zle') }} źle</li>
          <li class="diagnostic-summary__key--unknown">{{ count('nie-wiem') }} nie wiem</li>
        </ul>
      </div>
      <div class="diagnostic-summary__actions">
        <RouterLink class="diagnostic-summary__button" :to="next.to">{{ next.label }}</RouterLink>
        <button
          type="button"
          class="diagnostic-summary__button diagnostic-summary__button--quiet"
          @click="$emit('again')"
        >
          Jeszcze raz
        </button>
      </div>
    </section>

    <section class="diagnostic-summary__card" aria-labelledby="diagnostic-route">
      <h2 id="diagnostic-route" class="diagnostic-summary__heading">Twoja trasa</h2>
      <p class="diagnostic-summary__note">
        Słupek to punkty za temat na egzaminie, w paski te do zdobycia. Stuknij stację, żeby
        zobaczyć zadanie.
      </p>
      <DiagnosticRoute :map="map" :tasks="tasks" :answers="answers" :results="results" />
    </section>
  </div>
</template>

<style scoped>
.diagnostic-summary {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.25rem;
}

/* Granat jak na wizytówce, taki sam w jasnym i ciemnym motywie. */
.diagnostic-summary__hero {
  --good: #4fd98a;
  --bad: #ff7d6b;
  --unknown: #7f8dc4;

  display: grid;
  justify-items: center;
  gap: 1.5rem;
  padding: clamp(1.5rem, 1rem + 2vw, 2.5rem);
  border-radius: 1.5rem;
  background:
    linear-gradient(rgb(255 255 255 / 0.05) 1px, transparent 1px) 0 0 / 1.5rem 1.5rem,
    linear-gradient(90deg, rgb(255 255 255 / 0.05) 1px, transparent 1px) 0 0 / 1.5rem 1.5rem,
    #18214e;
  color: #ffffff;
  text-align: center;
}

.diagnostic-summary__side {
  display: grid;
  justify-items: inherit;
  gap: 0.5rem;
  max-width: 22rem;
}

.diagnostic-summary__gain {
  font-size: clamp(3rem, 2rem + 5vw, 4.5rem);
  font-weight: 850;
  font-stretch: 76%;
  line-height: 0.95;
}

.diagnostic-summary__legend {
  display: flex;
  flex-wrap: wrap;
  justify-content: inherit;
  gap: 0.4rem 1rem;
  margin: 0.5rem 0 0;
  padding: 0;
  font-weight: 650;
  list-style: none;
}

.diagnostic-summary__legend li {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}

.diagnostic-summary__legend li::before {
  content: '';
  width: 0.75rem;
  height: 0.75rem;
  border-radius: 999px;
  background: var(--key);
}

.diagnostic-summary__key--good {
  --key: var(--good);
}

.diagnostic-summary__key--bad {
  --key: var(--bad);
}

.diagnostic-summary__key--unknown {
  --key: var(--unknown);
}

.diagnostic-summary__actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.75rem;
}

.diagnostic-summary__button {
  display: inline-flex;
  align-items: center;
  min-height: 3rem;
  padding: 0.6em 1.4em;
  border: 2px solid #ffffff;
  border-radius: 999px;
  background: #ffffff;
  color: #18214e;
  font: inherit;
  font-weight: 700;
  text-decoration: none;
  cursor: pointer;
}

.diagnostic-summary__button--quiet {
  background: transparent;
  color: #ffffff;
}

.diagnostic-summary__card {
  padding: clamp(1.25rem, 1rem + 1vw, 1.75rem);
  border-radius: 1.5rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.diagnostic-summary__heading {
  font-size: 1.5rem;
  font-weight: 800;
  font-stretch: 85%;
}

.diagnostic-summary__note {
  margin-block: 0.35rem 1rem;
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

@media (min-width: 44rem) {
  .diagnostic-summary__hero {
    grid-template-columns: auto minmax(0, 1fr);
    align-items: center;
    justify-items: start;
    column-gap: 2.5rem;
    text-align: left;
  }

  .diagnostic-summary__legend {
    justify-content: start;
  }

  .diagnostic-summary__actions {
    grid-column: 1 / -1;
    justify-content: start;
  }
}
</style>
