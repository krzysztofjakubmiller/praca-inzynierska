<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import PaceChart from '@/components/sheet/PaceChart.vue'
import TimeChart from '@/components/sheet/TimeChart.vue'
import StatCard from '@/components/stats/StatCard.vue'
import { fastestTask, hardestWin, longestStreak } from '@/sheetAnalysis'
import { finalPoints, formatTime, taskNumber, type SheetResult } from '@/sheets'

const props = defineProps<{ result: SheetResult }>()

// Szerokość kartki A4 bez marginesów. Wykres z telefonu byłby na niej rozciągnięty.
const PAPER = 640
const printing = ref(false)
const canPrint = typeof window.print === 'function'

// Liczone z zadań na bieżąco, bo ocena konduktora i ręczne punkty zmieniają wynik po oddaniu.
const points = computed(() => props.result.tasks.reduce((sum, task) => sum + finalPoints(task), 0))
const percent = computed(() => Math.round((points.value / props.result.max_points) * 100))
const heading = computed(() => {
  if (percent.value >= 85) return 'Świetny przejazd!'
  if (percent.value >= 50) return 'Dobry przejazd!'
  return 'Trasa przejechana!'
})

const highlights = computed(() => {
  const { tasks, minutes, used_seconds } = props.result
  const list: { name: string; value: string; note: string }[] = []
  const streak = longestStreak(tasks)
  if (streak > 1) {
    list.push({
      name: 'Najdłuższa seria',
      value: `${streak}`,
      note: 'zadań z rzędu na komplet punktów',
    })
  }
  const fastest = fastestTask(tasks)
  if (fastest) {
    list.push({
      name: 'Ekspres',
      value: formatTime(fastest.seconds),
      note: `zad. ${taskNumber(fastest)}, plan ${formatTime(fastest.plan_seconds)}`,
    })
  }
  const hardest = hardestWin(tasks)
  if (hardest) {
    list.push({
      name: 'Wytrwałość',
      value: formatTime(hardest.seconds),
      note: `zad. ${taskNumber(hardest)}, do skutku i na komplet punktów`,
    })
  }
  const spare = minutes * 60 - used_seconds
  if (spare >= 60) {
    list.push({ name: 'Zapas czasu', value: formatTime(spare), note: 'do końca egzaminu' })
  }
  return list
})

async function print() {
  printing.value = true
  await nextTick()
  window.print()
  printing.value = false
}
</script>

<template>
  <div class="analysis">
    <section class="analysis__score">
      <p class="analysis__heading">{{ heading }}</p>
      <p class="analysis__points">
        <strong>{{ points }}</strong> z {{ result.max_points }} pkt
        <span>{{ percent }}%</span>
      </p>
      <p>Czas: {{ formatTime(result.used_seconds) }} z {{ formatTime(result.minutes * 60) }}</p>
      <p class="analysis__date">
        {{ new Date(result.finished_at).toLocaleDateString('pl-PL', { dateStyle: 'long' }) }}
        · matmapokolei.pl
      </p>
      <button
        v-if="canPrint"
        type="button"
        class="button button--quiet analysis__print"
        @click="print"
      >
        Wydrukuj albo zapisz PDF
      </button>
    </section>

    <ul v-if="highlights.length" class="analysis__highlights">
      <li v-for="item in highlights" :key="item.name" class="analysis__highlight">
        <span class="analysis__name">{{ item.name }}</span>
        <strong>{{ item.value }}</strong>
        <span class="analysis__note">{{ item.note }}</span>
      </li>
    </ul>

    <StatCard
      v-slot="{ width }"
      title="Punkty w czasie"
      note="Każda kropka to zadanie. Gdy trasa biegnie nad przerywaną linią, tempo jest szybsze, niż wymaga egzamin. Liczy się czas przy zadaniach, bez przerw."
    >
      <PaceChart :result="result" :width="printing ? PAPER : width" />
    </StatCard>

    <StatCard
      v-slot="{ width }"
      title="Czas przy każdym zadaniu"
      note="W minutach. Pozioma kreska to plan: czas egzaminu rozłożony na zadania według punktów."
    >
      <TimeChart :result="result" :width="printing ? PAPER : width" />
    </StatCard>

    <ul class="analysis__legend">
      <li><span class="analysis__key analysis__key--full" />komplet punktów</li>
      <li><span class="analysis__key analysis__key--partial" />część punktów</li>
      <li><span class="analysis__key analysis__key--none" />0 punktów</li>
    </ul>
  </div>
</template>

<style scoped>
.analysis {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.75rem;
}

.analysis__score,
.analysis__highlight {
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.analysis__score {
  display: grid;
  gap: 0.35rem;
  padding: clamp(1.25rem, 1rem + 1vw, 1.75rem);
  border-top: 6px solid var(--exam);
}

.analysis__heading {
  color: var(--exam);
  font-size: 1.25rem;
  font-weight: 800;
}

.analysis__points {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  font-size: 1.125rem;
  font-weight: 650;
}

.analysis__points strong {
  font-size: clamp(2.75rem, 2.2rem + 2.5vw, 4rem);
  font-weight: 800;
  font-stretch: 82%;
  line-height: 1;
}

.analysis__points span,
.analysis__date,
.analysis__note {
  color: var(--ink-soft);
}

.analysis__date,
.analysis__note {
  font-size: 0.875rem;
}

.analysis__print {
  justify-self: start;
  margin-top: 0.5rem;
}

.analysis__highlights {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(9.5rem, 1fr));
  gap: 0.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.analysis__highlight {
  display: grid;
  align-content: start;
  gap: 0.15rem;
  padding: 0.875rem 1rem;
}

.analysis__name {
  font-size: 0.875rem;
  font-weight: 700;
}

.analysis__highlight strong {
  font-size: 1.75rem;
  font-weight: 800;
  font-stretch: 82%;
  font-variant-numeric: tabular-nums;
  line-height: 1.1;
}

.analysis__legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1.25rem;
  margin: 0;
  padding: 0 0.25rem;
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
  border: 2px solid var(--danger);
}

@media print {
  .analysis {
    display: block;
  }

  .analysis > * {
    margin-bottom: 0.75rem;
    break-inside: avoid;
  }

  .analysis__score {
    gap: 0.15rem;
    padding: 0.75rem 1.25rem;
  }

  .analysis__print {
    display: none;
  }

  .analysis__highlights {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .analysis :deep(.stat-card__note) {
    max-width: none;
  }
}
</style>
