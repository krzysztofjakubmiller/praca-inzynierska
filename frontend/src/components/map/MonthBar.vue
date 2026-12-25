<script setup lang="ts">
import type { StudyPlan } from '@/maps/studyPlan'
import { plural } from '@/utils/plural'

defineProps<{
  plan: StudyPlan
  /** Miesiąc, którego stacje są wyróżnione na mapie. */
  selected?: string
}>()

/** Ponowny wybór miesiąca go odznacza, żeby dało się zobaczyć całą mapę. */
const emit = defineEmits<{ select: [key: string | undefined] }>()

const SHORT = ['sty', 'lut', 'mar', 'kwi', 'maj', 'cze', 'lip', 'sie', 'wrz', 'paź', 'lis', 'gru']

const shortName = (key: string) => SHORT[Number(key.slice(5)) - 1]
const fullName = (key: string) =>
  new Date(`${key}-01T12:00`).toLocaleDateString('pl-PL', { month: 'long', year: 'numeric' })
const content = (count: number) =>
  count ? `${count} ${plural(count, ['stacja', 'stacje', 'stacji'])}` : 'powtórki'
</script>

<template>
  <div class="month-bar">
    <div class="month-bar__months" role="group" aria-label="Plan nauki na miesiące">
      <button
        v-for="month in plan.months"
        :key="month.key"
        type="button"
        class="month-bar__month"
        :aria-label="`${fullName(month.key)}, ${content(month.stations.length)}`"
        :aria-pressed="month.key === selected"
        @click="emit('select', month.key === selected ? undefined : month.key)"
      >
        <strong>{{ shortName(month.key) }}</strong>
        <span>{{ content(month.stations.length) }}</span>
      </button>
    </div>
    <p v-if="plan.hurry" class="month-bar__hurry">
      Mało czasu: najpierw tematy za najwięcej punktów
    </p>
    <p v-else-if="plan.easy" class="month-bar__hurry">Byle zdać: najpierw najłatwiejsze tematy</p>
  </div>
</template>

<style scoped>
.month-bar {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 0.25rem;
  height: var(--plan-h);
  border-bottom: 1px solid var(--hairline);
}

.month-bar__months {
  display: flex;
  gap: 0.375rem;
  padding-inline: var(--gutter);
  overflow-x: auto;
  scrollbar-width: none;
}

.month-bar__month {
  display: flex;
  flex: 1 0 3.75rem;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  max-width: 9rem;
  height: 2.75rem;
  padding: 0;
  border: 1.5px solid var(--hairline);
  border-radius: 0.625rem;
  background: transparent;
  color: var(--ink);
  font: inherit;
  line-height: 1.15;
  cursor: pointer;
}

.month-bar__month:hover {
  border-color: var(--ink);
}

.month-bar__month:focus-visible {
  outline-offset: -3px;
}

.month-bar__month[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--ground);
}

.month-bar__month strong {
  font-size: 0.9375rem;
}

.month-bar__month span {
  font-size: 0.75rem;
}

.month-bar__hurry {
  padding-inline: var(--gutter);
  overflow: hidden;
  font-size: 0.8125rem;
  line-height: 1.25;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
