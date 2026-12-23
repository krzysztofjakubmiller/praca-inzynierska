<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import type { RankedTopic } from '@/analysis'
import type { Exam } from '@/config/exams'
import { TOPIC_MAPS } from '@/maps'
import type { LineColor } from '@/maps/types'
import { treemap, type Tile } from '@/treemap'

const props = defineProps<{ exam: Exam['id']; ranking: RankedTopic[]; fullPoints: number }>()

const PADDING = 12
const SMALLEST_FONT = 12
const LARGEST_FONT = 20
const LINE_HEIGHT = 1.15
// Przybliżona szerokość litery w stosunku do wielkości pisma.
const LETTER = 0.61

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

const lines = computed(() => TOPIC_MAPS.find((map) => map.examId === props.exam)!.graph.lines)

// Stacja przesiadkowa leży na kilku liniach. Liczy się do pierwszej, żeby suma się zgadzała.
const groups = computed(() => {
  const total = props.ranking.reduce((sum, topic) => sum + topic.tier, 0)
  const topics = props.ranking
    .filter((topic) => topic.tier > 0)
    .map((topic) => ({
      id: topic.id,
      name: topic.name,
      line: lines.value.find((line) => line.stations.includes(topic.code))!,
      points: (topic.tier / total) * props.fullPoints,
    }))
  return lines.value
    .map((line) => {
      const own = topics.filter((topic) => topic.line === line)
      return { line, topics: own, points: own.reduce((sum, topic) => sum + topic.points, 0) }
    })
    .filter((group) => group.topics.length > 0)
    .sort((a, b) => b.points - a.points)
})
const chosen = computed(() => {
  const topics = groups.value.flatMap((group) => group.topics)
  return topics.find((topic) => topic.id === chosenId.value) ?? topics[0]
})

function lineColor(color: LineColor) {
  // Żółta i pomarańczowa są jasne w każdym motywie, pozostałe tylko w ciemnym.
  const text = color === 1 || color === 5 ? '#101421' : 'var(--surface)'
  return { background: `var(--line-${color})`, color: text }
}

function tileStyle(name: string, x: number, y: number, tile: Tile) {
  const words = name.split(' ')
  const longest = Math.max(...words.map((word) => word.length))
  // Najgorszy przypadek to każde słowo w osobnym wierszu, a pod nimi jeszcze punkty.
  const font = Math.min(
    LARGEST_FONT,
    (tile.width - PADDING) / (longest * LETTER),
    (tile.height - PADDING) / ((words.length + 1) * LINE_HEIGHT),
  )
  return {
    short: font < SMALLEST_FONT,
    place: {
      left: `${x + tile.x}px`,
      top: `${y + tile.y}px`,
      width: `${tile.width}px`,
      height: `${tile.height}px`,
      fontSize: `${Math.max(font, SMALLEST_FONT)}px`,
    },
  }
}

// Najpierw prostokąt dzieli się na linie, a potem każda linia na swoje tematy.
const tiles = computed(() => {
  if (!width.value) return []
  const blocks = treemap(
    groups.value.map((group) => group.points),
    width.value,
    height.value,
  )
  return groups.value.flatMap((group, groupIndex) => {
    const block = blocks[groupIndex]!
    const inside = treemap(
      group.topics.map((topic) => topic.points),
      block.width,
      block.height,
    )
    return group.topics.map((topic, index) => ({
      ...topic,
      ...tileStyle(topic.name, block.x, block.y, inside[index]!),
    }))
  })
})
</script>

<template>
  <div class="map">
    <ul class="map__legend">
      <li v-for="group in groups" :key="group.line.id">
        <span class="map__swatch" :style="lineColor(group.line.color)" />
        {{ group.line.name }} <strong>{{ decimal.format(group.points) }} pkt</strong>
      </li>
    </ul>
    <div ref="box" class="map__box" :style="{ height: `${height}px` }">
      <button
        v-for="tile in tiles"
        :key="tile.id"
        type="button"
        class="map__tile"
        :style="tile.place"
        :aria-label="tile.name"
        :aria-pressed="tile.id === chosen?.id"
        @click="chosenId = tile.id"
      >
        <span
          class="map__fill"
          :class="{ 'map__fill--short': tile.short }"
          :style="lineColor(tile.line.color)"
        >
          {{ tile.name }}
          <span v-if="!tile.short" class="map__points">{{ decimal.format(tile.points) }} pkt</span>
        </span>
      </button>
    </div>
    <p v-if="chosen" class="map__chosen" aria-live="polite">
      <strong>{{ chosen.name }}</strong
      >: {{ decimal.format(chosen.points) }} pkt w arkuszu, linia
      {{ chosen.line.name.toLowerCase() }}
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
  margin: 0;
  padding: 0;
  list-style: none;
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
