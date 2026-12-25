<script setup lang="ts">
import { computed } from 'vue'
import { dayText, homeworkTitle, KIND_NAMES } from '@/homework'
import { sheetTitle } from '@/sheets'
import { plural, TASK_FORMS } from '@/utils/plural'
import type { WeekReport } from '@/weekly'

const props = defineProps<{ report: WeekReport }>()

const days = computed(() =>
  props.report.days.map((count, index) => {
    const date = new Date(`${props.report.first_day}T00:00`)
    date.setDate(date.getDate() + index)
    return { count, name: date.toLocaleDateString('pl-PL', { weekday: 'short' }) }
  }),
)
const activeDays = computed(() => props.report.days.filter((count) => count > 0).length)
const change = computed(() => {
  const difference = props.report.tasks - props.report.previous_tasks
  if (!difference) return 'tyle samo co tydzień wcześniej'
  const more = difference > 0 ? 'więcej' : 'mniej'
  return `o ${Math.abs(difference)} ${more} niż tydzień wcześniej`
})

function workState(work: WeekReport['homework'][number]): string {
  if (work.result) return `${work.result.points}/${work.result.max_points} pkt`
  if (work.finished) return 'zrobione'
  return work.total && work.done ? `${work.done} z ${work.total}` : 'do zrobienia'
}
</script>

<template>
  <div class="week-summary">
    <section class="week-summary__card">
      <p class="week-summary__text">{{ report.summary }}</p>
      <p class="week-summary__tip"><strong>Co możesz zrobić:</strong> {{ report.tip }}</p>
    </section>

    <section class="week-summary__card">
      <h2>Nauka w tym tygodniu</h2>
      <ol class="week-summary__days">
        <li
          v-for="day in days"
          :key="day.name"
          :class="{ 'week-summary__day--on': day.count }"
          :aria-label="`${day.name}: ${day.count} ${plural(day.count, TASK_FORMS)}`"
        >
          <span class="week-summary__dot" aria-hidden="true" />
          {{ day.name }}
        </li>
      </ol>
      <dl class="week-summary__numbers">
        <div>
          <dt>Dni nauki</dt>
          <dd>{{ activeDays }} z 7</dd>
        </div>
        <div>
          <dt>Zadania</dt>
          <dd>{{ report.tasks }}</dd>
          <dd class="week-summary__note">{{ change }}</dd>
        </div>
      </dl>
    </section>

    <section v-if="report.sheets.length" class="week-summary__card">
      <h2>Całe arkusze</h2>
      <ul class="week-summary__rows">
        <li v-for="sheet in report.sheets" :key="sheet.id">
          <span>{{ sheetTitle({ ...sheet, variant_name: null }) }}</span>
          <strong>{{ sheet.points }}/{{ sheet.max_points }} pkt</strong>
        </li>
      </ul>
    </section>

    <section v-if="report.homework.length" class="week-summary__card">
      <h2>Praca domowa</h2>
      <ul class="week-summary__rows">
        <li v-for="(work, index) in report.homework" :key="index">
          <span>
            {{ homeworkTitle(work) }}
            <span class="week-summary__note">
              {{ KIND_NAMES[work.kind] }}
              <template v-if="work.due_at">· {{ dayText(work.due_at) }}</template>
            </span>
          </span>
          <strong>{{ workState(work) }}</strong>
        </li>
      </ul>
    </section>

    <section v-if="report.practised.length" class="week-summary__card">
      <h2>Ćwiczone tematy</h2>
      <ul class="week-summary__rows">
        <li v-for="topic in report.practised" :key="topic.name">
          <span>{{ topic.name }}</span>
          <strong>{{ topic.tasks }} {{ plural(topic.tasks, TASK_FORMS) }}</strong>
        </li>
      </ul>
    </section>

    <section v-if="report.to_practise.length" class="week-summary__card">
      <h2>Warto do tego wrócić</h2>
      <p class="week-summary__note">Zdobyte punkty w ostatnich czterech tygodniach.</p>
      <ul class="week-summary__bars">
        <li v-for="topic in report.to_practise" :key="topic.name">
          <span>{{ topic.name }}</span>
          <span class="week-summary__bar" aria-hidden="true">
            <span :style="{ width: `${topic.percent}%` }" />
          </span>
          <strong>{{ topic.percent }}%</strong>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.week-summary {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1rem;
}

.week-summary__card {
  display: grid;
  gap: 0.9rem;
  padding: 1.25rem;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.week-summary__card h2 {
  font-size: 1.125rem;
  font-weight: 750;
}

.week-summary__text {
  font-size: 1.125rem;
  line-height: 1.5;
}

.week-summary__tip {
  padding-top: 0.9rem;
  border-top: 1px solid var(--hairline);
}

.week-summary__days {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  padding: 0;
  color: var(--ink-soft);
  font-size: 0.8125rem;
  text-align: center;
  list-style: none;
}

.week-summary__dot {
  display: block;
  width: 1.75rem;
  height: 1.75rem;
  margin: 0 auto 0.3rem;
  border: 3px solid var(--track);
  border-radius: 50%;
}

.week-summary__day--on .week-summary__dot {
  border-color: var(--ink);
  background: var(--ink);
}

.week-summary__numbers {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.25rem;
  margin: 0;
}

.week-summary__numbers dt,
.week-summary__note {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.week-summary__numbers dd {
  margin: 0;
}

.week-summary__numbers dt + dd {
  font-size: 1.75rem;
  font-weight: 750;
  line-height: 1.2;
}

.week-summary__rows,
.week-summary__bars {
  display: grid;
  padding: 0;
  list-style: none;
}

.week-summary__rows li {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 1rem;
  padding-block: 0.6rem;
}

.week-summary__rows li + li {
  border-top: 1px solid var(--hairline);
}

.week-summary__rows .week-summary__note {
  display: block;
}

.week-summary__rows strong {
  flex: none;
}

.week-summary__bars {
  gap: 0.9rem;
}

.week-summary__bars li {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(3rem, 1fr) 2.75rem;
  align-items: center;
  gap: 0.75rem;
  overflow-wrap: anywhere;
}

.week-summary__bars strong {
  text-align: right;
}

.week-summary__bar {
  height: 0.5rem;
  border-radius: 999px;
  background: var(--track);
}

.week-summary__bar span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--ink);
}
</style>
