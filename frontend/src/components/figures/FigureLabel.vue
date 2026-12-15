<script setup lang="ts">
import MathText from '@/components/task/MathText.vue'

defineProps<{ at: [number, number]; text: string }>()

// SVG nie składa wzorów, więc napis to HTML z KaTeX wstawiony w foreignObject. Pole jest
// szersze niż napis, a sam napis jest wyśrodkowany na punkcie at. data-tex czyta tablica, gdy
// przerabia rysunek na obraz dla Konduktora.
const WIDTH = 240
const HEIGHT = 40
</script>

<template>
  <foreignObject :x="at[0] - WIDTH / 2" :y="at[1] - HEIGHT / 2" :width="WIDTH" :height="HEIGHT" :data-tex="text">
    <div class="figure-label"><MathText :text="text" /></div>
  </foreignObject>
</template>

<style scoped>
/* Powiększony ułamek może być wyższy niż pole, a ucięty byłby nieczytelny. */
foreignObject {
  overflow: visible;
}

.figure-label {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--ink);
  font-family: KaTeX_Main, 'Times New Roman', serif;
  /* Układ współrzędnych powiększa napisy, gdy rysunek na ekranie jest mniejszy niż w viewBoxie. */
  font-size: calc(16px * var(--text-scale, 1));
  line-height: 1;
  white-space: nowrap;
}
</style>
