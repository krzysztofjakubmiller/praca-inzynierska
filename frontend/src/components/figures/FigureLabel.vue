<script setup lang="ts">
import { computed } from 'vue'
import { mathLines, textPieces } from '@/figureText'

const props = defineProps<{ at: [number, number]; text: string; size?: number }>()

// Napis jest zwykłym tekstem SVG, a nie KaTeX-em w foreignObject, bo Safari na iPhonie rysuje
// taki KaTeX w złym miejscu i w złym rozmiarze.
const spans = computed(() => {
  // Na początku 0.35, żeby środek cyfr i wielkich liter wypadł na wysokości punktu at.
  let height = 0.35
  return textPieces(props.text).map((piece) => {
    // dy przesuwa względem poprzedniego kawałka, a em to czcionka tego kawałka.
    const dy = (height - piece.rise) / piece.size
    height = piece.rise
    return { ...piece, dy }
  })
})

// Kreski z text-decoration mają w każdej przeglądarce inną grubość i nie łączą się ze znakiem
// pierwiastka, więc pierwiastek i kreska ułamkowa to zwykłe linie. Znak z czcionki jest
// niewidoczny i trzyma tylko miejsce.
const lines = computed(() =>
  mathLines(props.text).map(({ kind, x, width }) =>
    kind === 'root'
      ? `M${x + 0.04} -0.3L${x + 0.14} -0.36L${x + 0.28} 0.06L${x + 0.47} -0.88H${x + width + 0.04}`
      : `M${x - 0.04} -0.34H${x + width + 0.04}`,
  ),
)
</script>

<template>
  <g>
    <text
      class="figure-label"
      :class="{ 'figure-label--even-digits': spans.some((span) => span.line) }"
      :x="at[0]"
      :y="at[1]"
      :style="size ? { '--label-size': size } : undefined"
    >
      <tspan
        v-for="(span, index) in spans"
        :key="index"
        :dx="span.back ? `${-span.back}em` : undefined"
        :dy="span.dy ? `${span.dy}em` : undefined"
        :class="{ 'figure-label__math': span.math, 'figure-label__italic': span.italic }"
        :style="{
          fontSize: span.size === 1 ? undefined : `${span.size}em`,
          fill: span.text === '√' ? 'transparent' : undefined,
        }"
        >{{ span.text }}</tspan
      >
    </text>
    <g v-if="lines.length" :transform="`translate(${at[0]} ${at[1]})`">
      <path v-for="line in lines" :key="line" class="figure-label__line" :d="line" />
    </g>
  </g>
</template>

<style scoped>
.figure-label {
  fill: var(--ink);
  font-family: var(--font-sans);
  /* Układ współrzędnych powiększa napisy, gdy rysunek na ekranie jest mniejszy niż w viewBoxie. */
  font-size: calc(17px * var(--text-scale, 1) * var(--label-size, 1));
  text-anchor: middle;
}

/* Jedynka jest zwykle węższa od innych cyfr, przez co ułamek wychodził krzywo. */
.figure-label--even-digits {
  font-variant-numeric: tabular-nums;
}

/* Ścieżka jest w wysokościach czcionki, od linii pisma w dół o 0.35 od punktu at. */
.figure-label__line {
  transform: scale(calc(17 * var(--text-scale, 1))) translateY(0.35px);
  fill: none;
  stroke: var(--ink);
  stroke-width: 0.075;
  stroke-linejoin: round;
}

.figure-label__math {
  font-weight: 600;
}

.figure-label__italic {
  font-style: italic;
}
</style>
