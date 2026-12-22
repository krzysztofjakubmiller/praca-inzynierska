<script setup lang="ts">
import { computed } from 'vue'
import TaskStatement from '@/components/sheet/TaskStatement.vue'
import { firstStop, lineColor, topicName, type TopicResult } from '@/diagnostic'
import type { TopicMap } from '@/maps/types'
import type { PracticeTask } from '@/practice'

// Tematy arkusza jako trasa: kolor toru jak na mapie, słupek to punkty tematu na egzaminie.
const props = defineProps<{
  map: TopicMap
  tasks: PracticeTask[]
  answers: string[]
  results: TopicResult[]
}>()

const start = computed(() => firstStop(props.results))
const most = computed(() => Math.max(...props.results.map((item) => item.exam_points)))
const SIGNS = {
  dobrze: 'M6.5 12.5l3.7 3.7 7.3-8',
  zle: 'M7.5 7.5l9 9m0-9l-9 9',
  'nie-wiem': 'M9 9.2a3 3 0 1 1 4.4 2.7c-1 .5-1.4 1.1-1.4 2.1M12 17.6v.1',
}
const NAMES = { dobrze: 'dobrze', zle: 'źle', 'nie-wiem': 'nie wiem' }
const points = (value: number) => `${String(value).replace('.', ',')} pkt`
</script>

<template>
  <ol class="route">
    <li
      v-for="(item, index) in results"
      :key="item.topic"
      class="route__stop"
      :class="[`route__stop--${item.result}`, { 'route__stop--start': item.topic === start }]"
      :style="{ '--line': lineColor(map, item.topic) }"
    >
      <details>
        <summary class="route__row">
          <svg
            class="route__station"
            viewBox="0 0 24 24"
            role="img"
            :aria-label="NAMES[item.result]"
          >
            <path :d="SIGNS[item.result]" />
          </svg>
          <span class="route__name">
            {{ topicName(map, item.topic) }}
            <span v-if="item.topic === start" class="route__tag">Tu zacznij</span>
          </span>
          <span class="route__points">{{ points(item.exam_points) }}</span>
          <span class="route__track" aria-hidden="true">
            <span :style="{ width: `${(100 * item.exam_points) / most}%` }"></span>
          </span>
        </summary>
        <div class="route__task">
          <TaskStatement :task="tasks[index]!" />
          <p>
            Poprawna odpowiedź: <strong>{{ item.answer }}</strong>
            <template v-if="item.result === 'zle'">
              · Twoja: <strong>{{ answers[index] }}</strong>
            </template>
          </p>
        </div>
      </details>
    </li>
  </ol>
</template>

<style scoped>
.route {
  --station: 2.25rem;

  margin: 0;
  padding: 0;
  list-style: none;
}

.route__stop {
  --result: var(--ink-soft);

  position: relative;
}

.route__stop--dobrze {
  --result: var(--correct);
}

.route__stop--zle {
  --result: var(--danger);
}

/* Tor od środka tej stacji do środka następnej. */
.route__stop:not(:last-child)::before {
  content: '';
  position: absolute;
  top: 2.125rem;
  bottom: -2.125rem;
  left: calc(var(--station) / 2 - 0.25rem);
  width: 0.5rem;
  background: var(--line);
}

.route__row {
  display: grid;
  grid-template-columns: var(--station) minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.35rem 0.9rem;
  min-height: 4.25rem;
  list-style: none;
  cursor: pointer;
}

.route__row::-webkit-details-marker {
  display: none;
}

.route__station {
  position: relative;
  grid-row: span 2;
  width: var(--station);
  height: var(--station);
  border: 0.25rem solid var(--result);
  border-radius: 999px;
  background: var(--surface);
  fill: none;
  stroke: var(--result);
  stroke-width: 3.2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.route__stop--dobrze .route__station {
  background: var(--result);
  stroke: var(--surface);
}

.route__stop--start .route__station {
  box-shadow:
    0 0 0 0.2rem var(--surface),
    0 0 0 0.45rem var(--map-last);
}

.route__name {
  align-self: end;
  font-size: 1.0625rem;
  font-weight: 700;
  line-height: 1.2;
}

.route__tag {
  display: inline-block;
  margin-left: 0.35rem;
  padding: 0.15rem 0.55rem;
  border-radius: 999px;
  background: var(--map-last);
  color: #101421;
  font-size: 0.8125rem;
  white-space: nowrap;
}

.route__points {
  align-self: end;
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-variant-numeric: tabular-nums;
  font-weight: 650;
}

.route__track {
  grid-column: 2 / -1;
  align-self: start;
  height: 0.6rem;
  border-radius: 999px;
  background: var(--track);
}

.route__track span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: repeating-linear-gradient(
    -45deg,
    var(--result) 0 0.25rem,
    color-mix(in srgb, var(--result) 35%, var(--surface)) 0.25rem 0.5rem
  );
}

.route__stop--dobrze .route__track span {
  background: var(--result);
}

.route__task {
  display: grid;
  gap: 1rem;
  margin: 0.25rem 0 1rem calc(var(--station) + 0.9rem);
}

/* Najdłuższa nazwa bez spacji, „Prawdopodobieństwo”, ma się zmieścić obok punktów. */
@media (max-width: 22.4rem) {
  .route__row {
    column-gap: 0.6rem;
  }

  .route__name {
    font-size: 0.875rem;
  }

  .route__points {
    font-size: 0.8125rem;
  }
}
</style>
