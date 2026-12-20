<script setup lang="ts">
import { computed } from 'vue'
import ExamClock from '@/components/sheet/ExamClock.vue'
import PointsCity from '@/components/sheet/PointsCity.vue'
import PointsToRecover from '@/components/sheet/PointsToRecover.vue'
import SheetTicket from '@/components/sheet/SheetTicket.vue'
import { lostPoints } from '@/sheetAnalysis'
import { finalPoints, formatTime, type SheetResult } from '@/sheets'

const props = defineProps<{ result: SheetResult }>()

const canPrint = typeof window.print === 'function'

// Liczone z zadań na bieżąco, bo ocena konduktora i ręczne punkty zmieniają wynik po oddaniu.
const points = computed(() => props.result.tasks.reduce((sum, task) => sum + finalPoints(task), 0))
const percent = computed(() => Math.round((points.value / props.result.max_points) * 100))
const biggestLoss = computed(() => lostPoints(props.result.tasks)[0])
const overtime = computed(
  () => props.result.tasks.reduce((sum, task) => sum + task.seconds, 0) > props.result.minutes * 60,
)
const heading = computed(() => {
  if (percent.value >= 85) return 'Świetny przejazd!'
  if (percent.value >= 50) return 'Dobry przejazd!'
  return 'Trasa przejechana!'
})

function print() {
  window.print()
}
</script>

<template>
  <div class="analysis">
    <section class="analysis__card">
      <h2 class="analysis__title">{{ heading }}</h2>
      <p>
        {{ percent }}% punktów w {{ formatTime(result.used_seconds) }} z
        {{ formatTime(result.minutes * 60) }}.
      </p>
      <p class="analysis__note">
        Całe koło to {{ overtime ? 'cały czas przy zadaniach' : 'czas egzaminu' }}, a każde zadanie
        zajmuje tyle koła, ile trwało. Dotknij zadania.
      </p>
      <ExamClock :result="result" :points="points" />
      <ul class="analysis__legend">
        <li><span class="analysis__key analysis__key--full" />komplet punktów</li>
        <li><span class="analysis__key analysis__key--partial" />część punktów</li>
        <li><span class="analysis__key analysis__key--none" />0 punktów</li>
      </ul>
    </section>

    <section class="analysis__card">
      <h2 class="analysis__title">Miasto z punktów</h2>
      <p class="analysis__note">
        Każdy wieżowiec to temat, a każde piętro to punkt. Zdobyty punkt zapala światło.
      </p>
      <PointsCity :result="result" />
    </section>

    <section v-if="biggestLoss" class="analysis__card analysis__card--screen">
      <h2 class="analysis__title">Co by było, gdyby</h2>
      <p class="analysis__note">
        Najwięcej do odzyskania: {{ biggestLoss.name }}, {{ biggestLoss.lost }} pkt. Dotknij tematu,
        żeby zobaczyć wynik po jego nadrobieniu.
      </p>
      <PointsToRecover :result="result" :points="points" />
    </section>

    <section class="analysis__card">
      <h2 class="analysis__title">Bilet na pamiątkę</h2>
      <p class="analysis__note">
        Takiego kodu nie ma nikt inny. Każdy pasek to zadanie: im grubszy, tym dłużej trwało, im
        dłuższy, tym więcej punktów.
      </p>
      <SheetTicket :result="result" :points="points" />
      <button
        v-if="canPrint"
        type="button"
        class="button button--quiet analysis__print"
        @click="print"
      >
        Wydrukuj albo zapisz PDF
      </button>
    </section>
  </div>
</template>

<style scoped>
.analysis {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.75rem;
}

.analysis__card {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.5rem;
  padding: clamp(1.25rem, 1rem + 1vw, 1.75rem);
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.analysis__title {
  font-size: clamp(1.75rem, 1.4rem + 1.6vw, 2.5rem);
  font-weight: 850;
  font-stretch: 78%;
  line-height: 1.02;
}

.analysis__note {
  margin-bottom: 0.75rem;
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.analysis__print {
  justify-self: start;
  margin-top: 0.75rem;
}

.analysis__legend {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.25rem 1.25rem;
  margin: 0.25rem 0 0;
  padding: 0;
  color: var(--ink-soft);
  font-size: 0.875rem;
  list-style: none;
}

.analysis__legend li {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.analysis__key {
  width: 0.75rem;
  height: 0.75rem;
  border-radius: 50%;
}

.analysis__key--full {
  background: var(--exam);
}

.analysis__key--partial {
  background: var(--line-1);
}

.analysis__key--none {
  border: 2px solid var(--ink-soft);
}

@media print {
  .analysis {
    display: block;
  }

  .analysis__card {
    margin-bottom: 0.75rem;
    break-inside: avoid;
  }

  .analysis__card--screen,
  .analysis__print {
    display: none;
  }
}
</style>
