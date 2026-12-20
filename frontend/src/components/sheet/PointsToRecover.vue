<script setup lang="ts">
import { computed, ref } from 'vue'
import { lostPoints } from '@/sheetAnalysis'
import type { SheetResult } from '@/sheets'

const props = defineProps<{ result: SheetResult; points: number }>()

const picked = ref<string[]>([])
const topics = computed(() => lostPoints(props.result.tasks))
const reached = computed(() =>
  topics.value
    .filter((topic) => picked.value.includes(topic.name))
    .reduce((sum, topic) => sum + topic.lost, props.points),
)

function percent(points: number): string {
  return `${Math.round((points / props.result.max_points) * 100)}%`
}
</script>

<template>
  <div class="recover">
    <p class="recover__score" aria-live="polite">
      <strong>{{ reached }}</strong> z {{ result.max_points }} pkt, {{ percent(reached) }}
    </p>
    <div class="recover__rail" aria-hidden="true">
      <span class="recover__part recover__part--more" :style="{ width: percent(reached) }" />
      <span class="recover__part" :style="{ width: percent(points) }" />
    </div>
    <div class="recover__topics">
      <label v-for="topic in topics" :key="topic.name" class="recover__topic">
        <input v-model="picked" type="checkbox" :value="topic.name" />
        {{ topic.name }}
        <strong>+{{ topic.lost }}</strong>
      </label>
    </div>
  </div>
</template>

<style scoped>
.recover {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.875rem;
}

.recover__score {
  font-size: 1.125rem;
  font-weight: 650;
}

.recover__score strong {
  font-size: 4.5rem;
  font-weight: 850;
  font-stretch: 78%;
  font-variant-numeric: tabular-nums;
  line-height: 0.9;
}

.recover__rail {
  position: relative;
  height: 1.125rem;
  overflow: hidden;
  border-radius: 999px;
  background: var(--track);
}

.recover__part {
  position: absolute;
  inset: 0 auto 0 0;
  border-radius: inherit;
  background: var(--exam);
}

.recover__part--more {
  background: var(--line-1);
  transition: width 0.4s;
}

.recover__topics {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.recover__topic {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-height: 2.75rem;
  padding: 0.35rem 1rem;
  border-radius: 1.375rem;
  background: var(--ground);
  font-size: 0.9375rem;
  font-weight: 650;
  line-height: 1.2;
  cursor: pointer;
}

.recover__topic strong {
  font-size: 1.25rem;
  font-weight: 850;
}

.recover__topic input {
  position: absolute;
  opacity: 0;
}

.recover__topic:has(:checked) {
  background: var(--line-1);
  color: #101421;
}

.recover__topic:has(:focus-visible) {
  outline: 3px solid var(--ink);
  outline-offset: 2px;
}

@media (prefers-reduced-motion: reduce) {
  .recover__part--more {
    transition: none;
  }
}
</style>
