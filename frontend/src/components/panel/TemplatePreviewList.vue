<script setup lang="ts">
import MathText from '@/components/task/MathText.vue'
import TaskFigure from '@/components/figures/TaskFigure.vue'
import { coordinatePlaneSpan, numberLineRange } from '@/figures'
import type { TemplatePreview } from '@/panel/api'

// Oryginał i warianty obok siebie, tak jak zobaczy je uczeń.
defineProps<{ items: TemplatePreview[] }>()

function title(item: TemplatePreview): string {
  if (!item.variant) return 'Oryginał'
  return Object.entries(item.variant)
    .map(([name, value]) => `${name} = ${value}`)
    .join(', ')
}

function figuresOf(item: TemplatePreview) {
  const figures = Object.values(item.figures ?? {})
  return { range: numberLineRange(figures), span: coordinatePlaneSpan(figures) }
}
</script>

<template>
  <ol class="preview">
    <li v-for="item in items" :key="title(item)">
      <h3>{{ title(item) }}</h3>
      <MathText :text="item.content" />
      <TaskFigure
        v-if="item.figures?.content"
        :figure="item.figures.content"
        v-bind="figuresOf(item)"
      />
      <ol v-if="item.choices" class="preview__choices">
        <li v-for="(choice, label) in item.choices" :key="label">
          <strong>{{ label }}.</strong> <MathText :text="choice" />
          <TaskFigure
            v-if="item.figures?.[label]"
            :figure="item.figures[label]!"
            v-bind="figuresOf(item)"
          />
        </li>
      </ol>
      <p>Klucz: <MathText :text="item.answer" /></p>
    </li>
  </ol>
</template>

<style scoped>
.preview {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr));
  gap: 1rem;
  list-style: none;
  padding: 0;
}

.preview > li {
  display: grid;
  align-content: start;
  gap: 0.5rem;
  padding: 1rem;
  border: 1px solid var(--hairline);
  border-radius: 0.75rem;
}

.preview h3 {
  margin: 0;
  font-size: 1rem;
}

.preview__choices {
  display: grid;
  gap: 0.3rem;
  list-style: none;
  padding: 0;
}
</style>
