<script setup lang="ts">
import { computed } from 'vue'
import type { TopicResult } from '@/diagnostic'

const props = defineProps<{ results: TopicResult[] }>()

const right = computed(() => props.results.filter((item) => item.result === 'dobrze').length)
const total = computed(() => props.results.reduce((sum, item) => sum + item.exam_points, 0))

// Obwód pierścienia to wszystkie punkty, więc długość łuku mówi, ile temat waży na egzaminie.
const GAP = 0.45
const arcs = computed(() => {
  let start = 0
  return props.results.map((item) => {
    const arc = { topic: item.topic, result: item.result, start, length: item.exam_points - GAP }
    start += item.exam_points
    return arc
  })
})
</script>

<template>
  <div class="ring" aria-hidden="true">
    <svg viewBox="0 0 120 120" :style="{ '--total': total }">
      <circle
        v-for="(arc, index) in arcs"
        :key="arc.topic"
        class="ring__arc"
        :class="`ring__arc--${arc.result}`"
        cx="60"
        cy="60"
        r="51"
        :pathLength="total"
        :stroke-dasharray="`${arc.length} ${total}`"
        :stroke-dashoffset="-arc.start"
        :style="{ '--delay': `${index * 70}ms` }"
      />
    </svg>
    <p class="ring__score">
      <strong>{{ right }}</strong>
      <span>z {{ results.length }}</span>
    </p>
  </div>
</template>

<style scoped>
.ring {
  position: relative;
  width: clamp(11rem, 44vw, 14rem);
  aspect-ratio: 1;
}

.ring svg {
  width: 100%;
  height: 100%;
  rotate: -90deg;
}

.ring__arc {
  fill: none;
  stroke-width: 13;
  animation: ring-draw 0.5s var(--delay) ease-out backwards;
}

.ring__arc--dobrze {
  stroke: var(--good);
}

.ring__arc--zle {
  stroke: var(--bad);
}

.ring__arc--nie-wiem {
  stroke: var(--unknown);
}

.ring__score {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  justify-items: center;
  line-height: 1;
}

.ring__score strong {
  font-size: 4.5rem;
  font-weight: 850;
  font-stretch: 76%;
  line-height: 0.85;
}

.ring__score span {
  margin-top: 0.4rem;
  font-size: 1.125rem;
  font-weight: 650;
  opacity: 0.8;
}

@keyframes ring-draw {
  from {
    stroke-dasharray: 0 var(--total);
  }
}

@media (prefers-reduced-motion: reduce) {
  .ring__arc {
    animation: none;
  }
}
</style>
