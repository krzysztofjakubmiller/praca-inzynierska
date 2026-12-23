<script setup lang="ts">
import { ref } from 'vue'
import DrillPage from '@/components/DrillPage.vue'
import TimesTableCards from '@/components/TimesTableCards.vue'
import TimesTableTyping from '@/components/TimesTableTyping.vue'

const MODES = [
  { name: 'Fiszki', component: TimesTableCards },
  { name: 'Wpisywanie', component: TimesTableTyping },
]

const mode = ref(0)
</script>

<template>
  <DrillPage
    title="Tabliczka mnożenia"
    lead="Działania, których jeszcze nie umiesz, wracają częściej w obu trybach."
  >
    <div class="times__modes" role="group" aria-label="Tryb nauki">
      <button
        v-for="(item, index) in MODES"
        :key="item.name"
        type="button"
        class="times__mode"
        :aria-pressed="index === mode"
        @click="mode = index"
      >
        {{ item.name }}
      </button>
    </div>
    <component :is="MODES[mode]!.component" />
  </DrillPage>
</template>

<style scoped>
.times__modes {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.5rem;
}

.times__mode {
  min-height: 3rem;
  border: 2px solid var(--hairline);
  border-radius: 0.8rem;
  background: var(--surface);
  color: inherit;
  font: inherit;
  font-weight: 650;
  cursor: pointer;
}

.times__mode:hover {
  border-color: var(--ink);
}

.times__mode[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--ground);
}
</style>
