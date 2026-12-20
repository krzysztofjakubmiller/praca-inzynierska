<script setup lang="ts">
import { computed } from 'vue'
import { scoreGroups, type SheetResult } from '@/sheets'

const props = defineProps<{ result: SheetResult }>()

const groups = computed(() => scoreGroups(props.result.tasks))
// Wspólna wysokość piętra dla wszystkich grup: najwyższy budynek ma zmieścić się na ekranie.
const floor = computed(() => {
  const highest = Math.max(
    ...groups.value.flatMap((group) => group.topics.map((topic) => topic.max_points)),
  )
  return `${Math.min(34, 220 / highest)}px`
})
</script>

<template>
  <div class="city" :style="{ '--floor': floor }">
    <section v-for="group in groups" :key="group.title">
      <h3 v-if="groups.length > 1" class="city__group">
        {{ group.title }}: {{ group.points }}/{{ group.max_points }} pkt
      </h3>
      <ul class="city__topics">
        <li
          v-for="topic in group.topics"
          :key="topic.name"
          class="city__topic"
          :class="{ 'city__topic--full': topic.points === topic.max_points }"
        >
          <span class="city__building" aria-hidden="true">
            <span
              v-for="level in topic.max_points"
              :key="level"
              class="city__floor"
              :class="{ 'city__floor--lit': level <= topic.points }"
            >
              <i v-for="window in 2" :key="window" class="city__window" />
            </span>
          </span>
          <span class="city__name">{{ topic.name }} {{ topic.points }}/{{ topic.max_points }}</span>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.city {
  --building: #2c3a78;
  --window: #18214e;
  --light: #ffd35c;

  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.5rem;
}

:global(:root[data-theme='dark'] .city) {
  --building: color-mix(in srgb, var(--ink) 22%, var(--surface));
  --window: color-mix(in srgb, var(--ink) 5%, var(--ground));
}

.city__group {
  margin-bottom: 0.75rem;
  font-size: 1rem;
  font-weight: 700;
}

/* Dwa wspólne wiersze: budynki stoją na jednej linii, a nazwy zaczynają się pod nią. */
.city__topics {
  display: grid;
  grid-auto-columns: minmax(0, 3rem);
  grid-auto-flow: column;
  grid-template-rows: auto auto;
  gap: 0 3px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.city__topic {
  display: grid;
  grid-row: span 2;
  grid-template-rows: subgrid;
}

.city__building {
  display: flex;
  flex-direction: column-reverse;
  border-bottom: 4px solid var(--ink);
}

.city__floor {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 3px;
  height: var(--floor);
  padding: 4px 4px 2px;
  background: var(--building);
}

.city__floor:last-child {
  border-radius: 5px 5px 0 0;
}

.city__window {
  border-radius: 2px;
  background: var(--window);
}

.city__floor--lit .city__window {
  background: var(--light);
  box-shadow: 0 0 8px rgb(255 200 58 / 0.45);
}

.city__name {
  justify-self: center;
  padding-top: 0.5rem;
  color: var(--ink-soft);
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  writing-mode: vertical-rl;
}

.city__topic--full .city__name {
  color: var(--ink);
}

/* Światła zapalają się przy przewijaniu. Bez tej funkcji przeglądarki świecą od razu. */
@supports (animation-timeline: view()) {
  @media screen and (prefers-reduced-motion: no-preference) {
    .city__floor--lit .city__window {
      animation: city-light linear both;
      animation-timeline: view();
      animation-range: cover 12% cover 22%;
    }

    .city__floor--lit .city__window:nth-child(2) {
      animation-range: cover 18% cover 26%;
    }

    .city__floor--lit .city__window:nth-child(3) {
      animation-range: cover 22% cover 30%;
    }
  }
}

@media print {
  .city {
    --floor: 16px !important;
  }
}

@keyframes city-light {
  from {
    background: var(--window);
    box-shadow: none;
  }
}
</style>
