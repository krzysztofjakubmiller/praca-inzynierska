<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { taskColor, type RankedTopic } from '@/analysis'
import { treemap } from '@/treemap'

const props = defineProps<{ ranking: RankedTopic[]; fullPoints: number }>()

const PADDING = 12
const SMALLEST_FONT = 12
const LARGEST_FONT = 20
const LINE = 1.15
// Szerokość litery w stosunku do wielkości pisma, z zapasem na szerokie litery.
const LETTER = 0.62

const decimal = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 1 })

const box = ref<HTMLElement | null>(null)
const width = ref(0)
const height = computed(() => (width.value < 560 ? 520 : 420))
const chosenId = ref<number | null>(null)

const measure = () => (width.value = box.value!.clientWidth)
onMounted(() => {
  measure()
  window.addEventListener('resize', measure)
})
onBeforeUnmount(() => window.removeEventListener('resize', measure))

const topics = computed(() => {
  const present = props.ranking.filter((topic) => topic.tier > 0)
  const total = present.reduce((sum, topic) => sum + topic.tier, 0)
  return present.map((topic) => ({
    id: topic.id,
    name: topic.name,
    perSheet: (topic.tier / total) * props.fullPoints,
    perTask: topic.points / topic.tasks,
  }))
})
const costs = computed(() =>
  [...new Set(topics.value.map((topic) => Math.round(topic.perTask)))].sort((a, b) => a - b),
)
const highestCost = computed(() => Math.max(...costs.value))
const chosen = computed(
  () => topics.value.find((topic) => topic.id === chosenId.value) ?? topics.value[0],
)

const tiles = computed(() => {
  if (!width.value) return []
  const places = treemap(
    topics.value.map((topic) => topic.perSheet),
    width.value,
    height.value,
  )
  return topics.value.map((topic, index) => {
    const place = places[index]!
    const words = topic.name.split(' ')
    const longest = Math.max(...words.map((word) => word.length))
    // Najgorszy przypadek to każde słowo w osobnym wierszu, a pod nimi jeszcze punkty.
    const font = Math.min(
      LARGEST_FONT,
      (place.width - PADDING) / (longest * LETTER),
      (place.height - PADDING) / ((words.length + 1) * LINE),
    )
    return {
      ...topic,
      short: font < SMALLEST_FONT,
      style: {
        left: `${place.x}px`,
        top: `${place.y}px`,
        width: `${place.width}px`,
        height: `${place.height}px`,
        fontSize: `${Math.max(font, SMALLEST_FONT)}px`,
      },
      color: taskColor(Math.round(topic.perTask), highestCost.value),
    }
  })
})
</script>

<template>
  <div class="map">
    <p class="map__legend">
      Średnio za zadanie:
      <span v-for="cost in costs" :key="cost">
        <span class="map__swatch" :style="taskColor(cost, highestCost)" />
        ok. {{ cost }} pkt
      </span>
    </p>
    <div ref="box" class="map__box" :style="{ height: `${height}px` }">
      <button
        v-for="tile in tiles"
        :key="tile.id"
        type="button"
        class="map__tile"
        :style="tile.style"
        :aria-label="tile.name"
        :aria-pressed="tile.id === chosen?.id"
        @click="chosenId = tile.id"
      >
        <span class="map__fill" :class="{ 'map__fill--short': tile.short }" :style="tile.color">
          {{ tile.name }}
          <span v-if="!tile.short" class="map__points"
            >{{ decimal.format(tile.perSheet) }} pkt</span
          >
        </span>
      </button>
    </div>
    <p v-if="chosen" class="map__chosen" aria-live="polite">
      <strong>{{ chosen.name }}</strong
      >: {{ decimal.format(chosen.perSheet) }} pkt w arkuszu, jedno zadanie średnio za
      {{ decimal.format(chosen.perTask) }} pkt.
    </p>
  </div>
</template>

<style scoped>
.map {
  display: grid;
  gap: 0.75rem;
  margin-top: 0.75rem;
}

.map__legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 0.875rem;
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.map__swatch {
  display: inline-block;
  width: 0.875rem;
  height: 0.875rem;
  border-radius: 0.2rem;
  vertical-align: -0.1rem;
}

.map__box {
  position: relative;
}

.map__tile {
  position: absolute;
  padding: 1px;
  border: 0;
  background: none;
  font-family: inherit;
  text-align: left;
  cursor: pointer;
}

.map__fill {
  display: block;
  height: 100%;
  padding: 5px;
  border-radius: 0.375rem;
  font-weight: 650;
  line-height: 1.15;
  overflow: hidden;
}

.map__fill--short {
  text-overflow: ellipsis;
  white-space: nowrap;
}

.map__tile[aria-pressed='true'] .map__fill {
  outline: 3px solid var(--ink);
  outline-offset: -3px;
}

.map__points {
  display: block;
  font-size: max(0.75rem, 0.75em);
  font-weight: 500;
}

.map__chosen {
  line-height: 1.4;
}
</style>
