<script setup lang="ts">
import { computed, useId } from 'vue'
import type { Sketch } from '@/theory'

// Szkic paraboli do nierówności, jak w zeszycie: część nad osią zielona (tam f > 0), pod osią
// czerwona (f < 0), rozwiązanie grubą kreską na osi, kropki w miejscach zerowych. To szkic, nie
// wykres w skali: wysokość paraboli jest stała, liczy się tylko jej położenie względem osi.
const props = defineProps<{ sketch: Sketch }>()

const WIDTH = 340
const HEIGHT = 180
const DEPTH = 62
const MARGIN = 20

const clip = useId()

const drawing = computed(() => {
  const { a, b, c, sign } = props.sketch
  const f = (x: number) => a * x * x + b * x + c
  const vertex = -b / (2 * a)
  const delta = b * b - 4 * a * c
  const roots =
    delta > 0
      ? [(-b - Math.sqrt(delta)) / (2 * a), (-b + Math.sqrt(delta)) / (2 * a)].sort((m, n) => m - n)
      : delta === 0
        ? [vertex]
        : []
  // Zakres osi: miejsca zerowe z zapasem po bokach, a bez nich okolica wierzchołka.
  const spread = roots.length === 2 ? roots[1]! - roots[0]! : 2
  const from = Math.min(vertex, ...roots) - spread * 0.6
  const to = Math.max(vertex, ...roots) + spread * 0.6
  const top = f(vertex)
  const scaleX = (WIDTH - 2 * MARGIN) / (to - from)
  const scaleY = DEPTH / Math.max(Math.abs(top), Math.abs(f(from)) / 3, 1)
  // Oś stoi tak, żeby zmieściły się i wierzchołek, i ramiona.
  const axis = a > 0 ? (top < 0 ? 78 : 140) : top > 0 ? 112 : 40
  const X = (x: number) => MARGIN + (x - from) * scaleX
  const Y = (y: number) => axis - y * scaleY

  let path = ''
  for (let step = 0; step <= 120; step++) {
    const x = from + ((to - from) * step) / 120
    path += `${step ? 'L' : 'M'}${X(x).toFixed(1)},${Y(f(x)).toFixed(1)}`
  }

  const holds = (x: number) => {
    const value = f(x)
    if (sign === '>') return value > 1e-9
    if (sign === '>=') return value > -1e-9
    if (sign === '<') return value < -1e-9
    return value < 1e-9
  }
  const cuts = [from, ...roots, to]
  const solution = cuts
    .slice(1)
    .map((end, index) => ({ start: cuts[index]!, end }))
    .filter(({ start, end }) => holds((start + end) / 2))
    .map(({ start, end }) => ({ x1: X(start), x2: X(end) }))

  const filled = sign.includes('=')
  // Podpisy stoją na zewnątrz miejsc zerowych, po tej stronie osi, gdzie nie ma ramion: dla
  // a > 0 ramiona za miejscami zerowymi idą w górę, więc podpis pod osią, dla a < 0 nad nią.
  const labelY = a > 0 ? axis + 22 : axis - 12
  const dots = roots.map((root, index) => {
    const side = roots.length === 1 ? 0 : index === 0 ? -1 : 1
    return {
      x: X(root),
      labelX: X(root) + side * 8,
      anchor: side < 0 ? 'end' : side > 0 ? 'start' : 'middle',
      label: props.sketch.labels?.[index] ?? '',
    }
  })
  return { path, axis, solution, filled, labelY, dots }
})
</script>

<template>
  <svg
    class="theory-sketch"
    :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
    role="img"
    :aria-label="`Szkic paraboli, ramiona ${sketch.a > 0 ? 'w górę' : 'w dół'}`"
  >
    <defs>
      <clipPath :id="`${clip}-nad`">
        <rect x="0" y="-20" :width="WIDTH" :height="drawing.axis + 20" />
      </clipPath>
      <clipPath :id="`${clip}-pod`">
        <rect x="0" :y="drawing.axis" :width="WIDTH" :height="HEIGHT" />
      </clipPath>
    </defs>
    <path :d="drawing.path" class="theory-sketch__above" :clip-path="`url(#${clip}-nad)`" />
    <path :d="drawing.path" class="theory-sketch__below" :clip-path="`url(#${clip}-pod)`" />
    <line :x1="8" :y1="drawing.axis" :x2="WIDTH - 8" :y2="drawing.axis" class="theory-sketch__axis" />
    <path
      :d="`M${WIDTH - 15},${drawing.axis - 5} L${WIDTH - 7},${drawing.axis} L${WIDTH - 15},${drawing.axis + 5}`"
      class="theory-sketch__axis"
    />
    <text :x="WIDTH - 14" :y="drawing.axis - 9" class="theory-sketch__x">x</text>
    <line
      v-for="(piece, index) in drawing.solution"
      :key="`r${index}`"
      :x1="piece.x1"
      :x2="piece.x2"
      :y1="drawing.axis"
      :y2="drawing.axis"
      class="theory-sketch__solution"
    />
    <g v-for="(dot, index) in drawing.dots" :key="`d${index}`">
      <circle
        :cx="dot.x"
        :cy="drawing.axis"
        r="5.5"
        class="theory-sketch__dot"
        :class="{ 'theory-sketch__dot--filled': drawing.filled }"
      />
      <text
        :x="dot.labelX"
        :y="drawing.labelY"
        :text-anchor="dot.anchor"
        class="theory-sketch__label"
      >
        {{ dot.label }}
      </text>
    </g>
  </svg>
</template>

<style scoped>
.theory-sketch {
  display: block;
  width: 100%;
  max-width: 22rem;
  height: auto;
}

.theory-sketch__above,
.theory-sketch__below {
  fill: none;
  stroke-width: 2.6;
  stroke-linecap: round;
}

.theory-sketch__above {
  stroke: var(--correct);
}

.theory-sketch__below {
  stroke: var(--danger);
}

.theory-sketch__axis {
  fill: none;
  stroke: var(--ink);
  stroke-width: 1.6;
}

.theory-sketch__x {
  font-size: 13px;
  font-style: italic;
  fill: var(--ink);
}

.theory-sketch__solution {
  stroke: var(--theory-line);
  stroke-width: 6;
  opacity: 0.85;
}

.theory-sketch__dot {
  fill: var(--surface);
  stroke: var(--ink);
  stroke-width: 2;
}

.theory-sketch__dot--filled {
  fill: var(--ink);
}

.theory-sketch__label {
  font-size: 13px;
  font-weight: 650;
  fill: var(--ink);
}
</style>
