<script setup lang="ts">
import { computed } from 'vue'
import SheetResults from '@/components/stats/SheetResults.vue'
import StatCard from '@/components/stats/StatCard.vue'
import { formatTime } from '@/sheets'
import { average } from '@/stats/sheetStats'
import type { SheetScore } from '@/stats/stats'

const props = defineProps<{
  scores: readonly SheetScore[]
  target: number | null
  eighthGrade: boolean
}>()

const numbers = computed(() => {
  const percents = props.scores.map((score) => score.percent)
  return [
    { label: 'Ostatni wynik', value: `${percents[percents.length - 1]}%` },
    { label: 'Najlepszy wynik', value: `${Math.max(...percents)}%` },
    { label: 'Średni wynik', value: `${average(percents)}%` },
    {
      label: 'Średni czas',
      value: formatTime(average(props.scores.map((score) => score.seconds))),
    },
  ]
})
</script>

<template>
  <div class="numbers">
    <dl class="numbers__list">
      <div v-for="item in numbers" :key="item.label" class="numbers__item">
        <dt>{{ item.label }}</dt>
        <dd>{{ item.value }}</dd>
      </div>
    </dl>
    <StatCard v-slot="{ width }" title="Wyniki po kolei">
      <SheetResults :sheets="scores" :target="target" :hide-pass="eighthGrade" :width="width" />
    </StatCard>
  </div>
</template>

<style scoped>
.numbers,
.numbers__list {
  display: grid;
  gap: 0.75rem;
}

.numbers__list {
  grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr));
  margin: 0;
}

.numbers__item {
  padding: 1rem;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.numbers__item dt {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.numbers__item dd {
  margin: 0.2rem 0 0;
  font-size: 1.75rem;
  font-weight: 800;
  line-height: 1.1;
}
</style>
