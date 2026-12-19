<script setup lang="ts">
import { computed } from 'vue'
import { textPieces } from '@/figureText'

const props = defineProps<{ at: [number, number]; text: string }>()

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
</script>

<template>
  <text class="figure-label" :x="at[0]" :y="at[1]">
    <tspan
      v-for="(span, index) in spans"
      :key="index"
      :dx="span.back ? `${-span.back}em` : undefined"
      :dy="span.dy ? `${span.dy}em` : undefined"
      :class="{ 'figure-label__math': span.math, 'figure-label__italic': span.italic }"
      :style="{
        fontSize: span.size === 1 ? undefined : `${span.size}em`,
        textDecoration: span.line ?? undefined,
      }"
      >{{ span.text }}</tspan
    >
  </text>
</template>

<style scoped>
.figure-label {
  fill: var(--ink);
  font-family: var(--font-sans);
  /* Układ współrzędnych powiększa napisy, gdy rysunek na ekranie jest mniejszy niż w viewBoxie. */
  font-size: calc(17px * var(--text-scale, 1));
  text-anchor: middle;
}

.figure-label__math {
  font-weight: 600;
}

.figure-label__italic {
  font-style: italic;
}
</style>
