<script setup lang="ts">
import { computed } from 'vue'
import type { BarChartFigure } from '@/figures'

const props = defineProps<{ figure: BarChartFigure }>()

// Wszystkie diagramy mają jeden wygląd niezależnie od tego, jak były narysowane w arkuszu.
const PLOT_HEIGHT = 200
const SLOT = 44
// Przybliżona szerokość litery podpisu kategorii: dłuższe podpisy (np. „klasa VII”) poszerzają
// miejsce na słupek, żeby nie nachodziły na siebie.
const LETTER = 7.5
const BAR = 20
const BAR_GAP = 4
const TOP = 16
const TITLE = 22
const AXIS_NUMBERS = 34
const AXIS_TITLE = 20
const CATEGORY = 22
// Diagram poziomy: słupki w bok, kategorie od dołu do góry jak na arkuszach CKE.
const PLOT_WIDTH = 360
const ROW = 26
const SIDE_BAR = 14
const NUMBERS_BELOW = 22

// Krok osi: najmniejszy z 1, 2, 5, 10, 20, 50… przy którym kresek jest najwyżej 10.
function niceStep(max: number): number {
  for (let power = 1; ; power *= 10) {
    for (const step of [1, 2, 2.5, 5].map((base) => base * power)) {
      if (max / step <= 10) return step
    }
  }
}

const highest = computed(() => Math.max(...props.figure.charts.flatMap((chart) => chart.values)))
// Oś wartości nie musi zaczynać się od zera, np. wyniki skoku wzwyż od 196 cm.
const yMin = computed(() => props.figure.y_min ?? 0)
const step = computed(
  () => props.figure.y_step ?? niceStep((props.figure.y_max ?? highest.value) - yMin.value),
)
const yMax = computed(
  () =>
    props.figure.y_max ??
    yMin.value + Math.max(step.value, Math.ceil((highest.value - yMin.value) / step.value) * step.value),
)
const ticks = computed(() => {
  const values = []
  for (let value = yMin.value; value <= yMax.value + 1e-9; value += step.value) values.push(value)
  return values
})
const minorTicks = computed(() => {
  const minor = props.figure.y_minor_step
  if (!minor) return []
  const values = []
  for (let value = yMin.value + minor; value < yMax.value - 1e-9; value += minor) {
    if (!ticks.value.some((tick) => Math.abs(tick - value) < 1e-9)) values.push(value)
  }
  return values
})
const share = (value: number) => (value - yMin.value) / (yMax.value - yMin.value)

// Osobny panel na każdą serię albo jeden wspólny ze słupkami obok siebie i legendą.
const panels = computed(() =>
  props.figure.grouped
    ? [{ title: null, series: props.figure.charts.map((chart) => chart.values) }]
    : props.figure.charts.map((chart) => ({ title: chart.title, series: [chart.values] })),
)
const bars = computed(() => panels.value[0]!.series.length)
// Kolejne serie są coraz ciemniejsze, żeby dało się je odróżnić także na czarno-białym wydruku.
function shade(series: number) {
  if (!props.figure.grouped) return {}
  const strength = 25 + (75 * series) / Math.max(1, bars.value - 1)
  return {
    fill: `color-mix(in srgb, var(--figure-color, currentColor) ${strength}%, var(--surface))`,
  }
}

const titled = computed(() => panels.value.some((panel) => panel.title))
const left = computed(() => AXIS_NUMBERS + (props.figure.y_label ? AXIS_TITLE : 0))
const top = computed(() => TOP + (titled.value ? TITLE : 0))
const slot = computed(() =>
  Math.max(
    SLOT,
    bars.value * (BAR + BAR_GAP) + 24,
    ...props.figure.categories.map((category) => category.length * LETTER + 10),
  ),
)
const plotWidth = computed(() => props.figure.categories.length * slot.value)
const width = computed(() => left.value + plotWidth.value + 12)
const height = computed(
  () => top.value + PLOT_HEIGHT + CATEGORY + (props.figure.x_label ? AXIS_TITLE : 0) + 6,
)

const y = (value: number) => top.value + PLOT_HEIGHT * (1 - share(value))
const slotCenter = (index: number) => left.value + slot.value * (index + 0.5)
const barCenter = (index: number, series: number) =>
  slotCenter(index) + (series - (bars.value - 1) / 2) * (BAR + BAR_GAP)

const sideLeft = computed(
  () =>
    (props.figure.x_label ? AXIS_TITLE : 0) +
    Math.max(...props.figure.categories.map((category) => category.length * LETTER)) +
    14,
)
const plotHeight = computed(() => props.figure.categories.length * ROW)
const sideWidth = computed(() => sideLeft.value + PLOT_WIDTH + 16)
const sideHeight = computed(
  () => top.value + plotHeight.value + NUMBERS_BELOW + (props.figure.y_label ? AXIS_TITLE : 0) + 6,
)
const x = (value: number) => sideLeft.value + PLOT_WIDTH * share(value)
const rowCenter = (index: number) => top.value + plotHeight.value - ROW * (index + 0.5)
const number = (value: number) => String(Math.round(value * 100) / 100).replace('.', ',')
</script>

<template>
  <div v-if="figure.horizontal" class="bar-chart">
    <svg
      v-for="(chart, chartIndex) in figure.charts"
      :key="chartIndex"
      class="bar-chart__panel"
      :viewBox="`0 0 ${sideWidth} ${sideHeight}`"
      :style="{ maxWidth: `${sideWidth}px` }"
      role="img"
      :aria-label="chart.title ?? 'Diagram słupkowy'"
    >
      <text
        v-if="chart.title"
        :x="sideLeft + PLOT_WIDTH / 2"
        :y="TOP + 6"
        class="bar-chart__text"
      >
        {{ chart.title }}
      </text>

      <g class="bar-chart__grid">
        <path v-for="tick in minorTicks" :key="tick" :d="`M${x(tick)} ${top} V${top + plotHeight}`" />
      </g>
      <g class="bar-chart__grid" :class="{ 'bar-chart__grid--main': minorTicks.length }">
        <path v-for="tick in ticks" :key="tick" :d="`M${x(tick)} ${top} V${top + plotHeight}`" />
      </g>
      <text
        v-for="tick in ticks"
        :key="`n${tick}`"
        :x="x(tick)"
        :y="top + plotHeight + 18"
        class="bar-chart__text"
      >
        {{ number(tick) }}
      </text>

      <rect
        v-for="(value, index) in chart.values"
        :key="`b${index}`"
        :x="x(yMin)"
        :y="rowCenter(index) - SIDE_BAR / 2"
        :width="x(value) - x(yMin)"
        :height="SIDE_BAR"
        class="bar-chart__bar"
      />

      <path
        :d="`M${sideLeft} ${top} V${top + plotHeight} H${sideLeft + PLOT_WIDTH + 6}`"
        class="bar-chart__axis"
      />
      <text
        v-for="(category, index) in figure.categories"
        :key="`k${index}`"
        :x="sideLeft - 8"
        :y="rowCenter(index) + 5"
        class="bar-chart__text bar-chart__text--number"
      >
        {{ category }}
      </text>

      <text
        v-if="figure.y_label"
        :x="sideLeft + PLOT_WIDTH / 2"
        :y="top + plotHeight + NUMBERS_BELOW + 16"
        class="bar-chart__text"
      >
        {{ figure.y_label }}
      </text>
      <text
        v-if="figure.x_label"
        :transform="`translate(14 ${top + plotHeight / 2}) rotate(-90)`"
        class="bar-chart__text"
      >
        {{ figure.x_label }}
      </text>
    </svg>
  </div>
  <div v-else class="bar-chart">
    <svg
      v-for="(panel, panelIndex) in panels"
      :key="panelIndex"
      class="bar-chart__panel"
      :viewBox="`0 0 ${width} ${height}`"
      :style="{ maxWidth: `${width}px` }"
      role="img"
      :aria-label="panel.title ?? 'Diagram słupkowy'"
    >
      <text v-if="panel.title" :x="left + plotWidth / 2" :y="TOP + 6" class="bar-chart__text">
        {{ panel.title }}
      </text>

      <g class="bar-chart__grid">
        <path v-for="tick in minorTicks" :key="tick" :d="`M${left} ${y(tick)} H${left + plotWidth}`" />
      </g>
      <g class="bar-chart__grid" :class="{ 'bar-chart__grid--main': minorTicks.length }">
        <path v-for="tick in ticks" :key="tick" :d="`M${left} ${y(tick)} H${left + plotWidth}`" />
      </g>
      <text
        v-for="tick in ticks"
        :key="`n${tick}`"
        :x="left - 8"
        :y="y(tick) + 5"
        class="bar-chart__text bar-chart__text--number"
      >
        {{ number(tick) }}
      </text>

      <template v-for="(values, series) in panel.series" :key="`s${series}`">
        <template v-for="(value, index) in values" :key="`b${index}`">
          <rect
            :x="barCenter(index, series) - BAR / 2"
            :y="y(value)"
            :width="BAR"
            :height="y(yMin) - y(value)"
            class="bar-chart__bar"
            :class="{ 'bar-chart__bar--outlined': figure.grouped }"
            :style="shade(series)"
          />
          <text
            v-if="figure.show_values"
            :x="barCenter(index, series)"
            :y="y(value) - 6"
            class="bar-chart__text"
          >
            {{ number(value) }}
          </text>
        </template>
      </template>

      <path :d="`M${left} ${top - 6} V${y(yMin)} H${left + plotWidth}`" class="bar-chart__axis" />
      <text
        v-for="(category, index) in figure.categories"
        :key="`k${index}`"
        :x="slotCenter(index)"
        :y="y(yMin) + 18"
        class="bar-chart__text"
      >
        {{ category }}
      </text>

      <text
        v-if="figure.x_label"
        :x="left + plotWidth / 2"
        :y="y(yMin) + CATEGORY + 16"
        class="bar-chart__text"
      >
        {{ figure.x_label }}
      </text>
      <text
        v-if="figure.y_label"
        :transform="`translate(14 ${top + PLOT_HEIGHT / 2}) rotate(-90)`"
        class="bar-chart__text"
      >
        {{ figure.y_label }}
      </text>
    </svg>
    <ul v-if="figure.grouped" class="bar-chart__legend">
      <li v-for="(chart, series) in figure.charts" :key="series">
        <svg class="bar-chart__swatch" viewBox="0 0 16 16" aria-hidden="true">
          <rect
            x="1"
            y="1"
            width="14"
            height="14"
            class="bar-chart__bar bar-chart__bar--outlined"
            :style="shade(series)"
          />
        </svg>
        {{ chart.title }}
      </li>
    </ul>
  </div>
</template>

<style scoped>
.bar-chart {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 1rem 2rem;
}

/* Panele dzielą szerokość, a na wąskim ekranie przechodzą jeden pod drugi. */
.bar-chart__panel {
  display: block;
  flex: 1 1 16rem;
  min-width: 0;
  color: var(--ink);
}

.bar-chart__grid {
  stroke: var(--hairline);
  stroke-width: 1;
}

/* Przy gęstej siatce linie z liczbą są mocniejsze, żeby na telefonie dało się przeprowadzić
   wzrok od słupka do osi. */
.bar-chart__grid--main {
  stroke: color-mix(in srgb, currentColor 38%, var(--surface));
  stroke-width: 1.3;
}

.bar-chart__axis {
  fill: none;
  stroke: currentColor;
  stroke-width: 1.3;
}

.bar-chart__bar {
  fill: color-mix(in srgb, var(--figure-color, currentColor) 75%, var(--surface));
}

.bar-chart__bar--outlined {
  stroke: currentColor;
  stroke-width: 1;
}

.bar-chart__legend {
  display: flex;
  flex-basis: 100%;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.3rem 1.5rem;
  margin: 0;
  padding: 0;
  color: var(--ink);
  font-family: var(--font-sans);
  list-style: none;
}

.bar-chart__legend li {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.bar-chart__swatch {
  flex: none;
  width: 1rem;
  height: 1rem;
}

.bar-chart__text {
  fill: currentColor;
  font-family: var(--font-sans);
  font-size: 14px;
  text-anchor: middle;
}

.bar-chart__text--number {
  text-anchor: end;
}
</style>
