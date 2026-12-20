<script setup lang="ts">
import { computed } from 'vue'
import { BADGES, type BadgeId } from '@/stats/badges'

const props = defineProps<{ earned: readonly BadgeId[] }>()

// Rysunki wstawione w stronę, a nie jako <img>, bo biorą kolory z motywu aplikacji.
const drawings = import.meta.glob<string>('@/assets/badges/*.svg', {
  query: '?raw',
  import: 'default',
  eager: true,
})

const has = (id: BadgeId) => props.earned.includes(id)

const badges = computed(() =>
  BADGES.filter((badge) => !badge.after || has(badge.after)).map((badge) => ({
    ...badge,
    drawing: drawings[`/src/assets/badges/${badge.id}.svg`],
  })),
)
</script>

<template>
  <ul class="badges">
    <li
      v-for="badge in badges"
      :key="badge.id"
      class="badges__item"
      :class="{ 'badges__item--missing': !has(badge.id) }"
    >
      <!-- eslint-disable-next-line vue/no-v-html -- rysunki z plików aplikacji -->
      <span class="badges__drawing" v-html="badge.drawing" />
      <span class="badges__name">{{ badge.name }}</span>
      <span class="badges__rule">
        <span class="badges__hidden">{{ has(badge.id) ? 'Zdobyta:' : 'Do zdobycia:' }}</span>
        {{ badge.rule }}
      </span>
    </li>
  </ul>
</template>

<style scoped>
.badges {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1.25rem 0.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

@container (min-width: 36rem) {
  .badges {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

.badges__item {
  display: grid;
  justify-items: center;
  align-content: start;
  text-align: center;
}

.badges__drawing {
  width: 5.5rem;
  height: 5.5rem;
}

.badges__drawing :deep(svg) {
  display: block;
  width: 100%;
  height: 100%;
}

.badges__item--missing .badges__drawing {
  opacity: 0.3;
  filter: grayscale(1);
}

.badges__name {
  margin-top: 0.5rem;
  font-weight: 700;
  line-height: 1.25;
}

.badges__rule {
  margin-top: 0.15rem;
  color: var(--ink-soft);
  font-size: 0.875rem;
  line-height: 1.35;
}

/* Dla czytnika ekranu; wzrokowo mówi to wyblakły rysunek. */
.badges__hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}
</style>
