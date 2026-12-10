<script setup lang="ts">
import type { Figure, PlaneSpan, Range } from '@/figures'
import BarChart from './BarChart.vue'
import CoordinatePlane from './CoordinatePlane.vue'
import NumberLine from './NumberLine.vue'
import PieChart from './PieChart.vue'
import PlaneFigure from './PlaneFigure.vue'
import SolidFigure from './SolidFigure.vue'
import TableFigure from './TableFigure.vue'

// range i span to wspólna skala wszystkich osi i układów jednego zadania. quiet: spokojniejszy
// rysunek figury na tablicy.
defineProps<{ figure: Figure; range?: Range; span?: PlaneSpan; quiet?: boolean }>()
</script>

<template>
  <NumberLine v-if="figure.type === 'os-liczbowa'" :figure="figure" :range="range" />
  <CoordinatePlane
    v-else-if="figure.type === 'uklad-wspolrzednych'"
    :figure="figure"
    :span="span"
  />
  <PlaneFigure v-else-if="figure.type === 'figura'" :figure="figure" :quiet="quiet" />
  <SolidFigure v-else-if="figure.type === 'bryla'" :figure="figure" />
  <BarChart v-else-if="figure.type === 'diagram-slupkowy'" :figure="figure" />
  <PieChart v-else-if="figure.type === 'diagram-kolowy'" :figure="figure" />
  <TableFigure v-else-if="figure.type === 'tabela'" :figure="figure" />
  <div v-else-if="figure.type === 'obok'" class="task-figure__side-by-side">
    <figure v-for="(inner, index) in figure.figures" :key="index" class="task-figure__item">
      <TaskFigure :figure="inner" :quiet="quiet" />
      <figcaption v-if="figure.captions?.[index]">{{ figure.captions[index] }}</figcaption>
    </figure>
  </div>
  <p v-else class="task-figure__missing">Rysunek (jeszcze niedostępny)</p>
</template>

<style scoped>
.task-figure__side-by-side {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: center;
  gap: 1.5rem 2.5rem;
}

/* Na wąskim ekranie rysunki schodzą jeden pod drugi. */
.task-figure__item {
  flex: 1 1 14rem;
  max-width: 24rem;
  margin: 0;
}

.task-figure__item figcaption {
  margin-top: 0.5rem;
  font-family: KaTeX_Main, 'Times New Roman', serif;
  text-align: center;
}

.task-figure__missing {
  padding: 1.5rem;
  border: 2px dashed var(--hairline);
  border-radius: 0.75rem;
  color: var(--ink-soft);
  text-align: center;
}
</style>
