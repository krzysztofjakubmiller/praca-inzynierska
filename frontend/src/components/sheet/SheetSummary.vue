<script setup lang="ts">
import { computed } from 'vue'
import { EXAMS } from '@/config/exams'
import { longestTasks, lostPoints, outcome, quickTasks } from '@/sheetAnalysis'
import { sheetTitle, taskNumber, topicScores, type SheetResult } from '@/sheets'
import { plural } from '@/utils/plural'

// Podsumowanie słowami na wydruk, dla kogoś, kto nie zna aplikacji, np. rodzica.
const props = defineProps<{ result: SheetResult; points: number }>()

const PASS = 30

const exam = computed(() => EXAMS.find((item) => item.id === props.result.exam)!.name)
const day = computed(() =>
  new Date(props.result.finished_at).toLocaleDateString('pl-PL', { dateStyle: 'long' }),
)
const percent = computed(() => toPercent(props.points))
const pass = computed(() => {
  if (props.result.exam !== 'matura-podstawowa') return ''
  const needed = Math.ceil((props.result.max_points * PASS) / 100)
  return props.points >= needed
    ? `To wynik powyżej progu zdania matury, który wynosi ${PASS}%.`
    : `Do progu zdania matury (${PASS}%) brakuje ${needed - props.points} pkt.`
})
const time = computed(() => {
  const spare = Math.round(props.result.minutes - props.result.used_seconds / 60)
  const used = `Rozwiązywanie zajęło ${duration(props.result.used_seconds / 60)}`
  const limit = `a na egzaminie jest ${duration(props.result.minutes)}`
  if (spare >= 1) return `${used}, ${limit}, więc zostało jeszcze ${duration(spare)}.`
  if (spare <= -1) return `${used}, ${limit}. Tempo warto poćwiczyć.`
  return `${used}, czyli tyle, ile trwa egzamin.`
})

const full = computed(() => props.result.tasks.filter((task) => outcome(task) === 'full').length)
const strong = computed(() =>
  topicScores(props.result.tasks)
    .filter((topic) => topic.points === topic.max_points)
    .sort((a, b) => b.max_points - a.max_points),
)
const weak = computed(() => lostPoints(props.result.tasks).slice(0, 3))
const possible = computed(
  () => props.points + weak.value.reduce((sum, topic) => sum + topic.lost, 0),
)
const quickest = computed(() => quickTasks(props.result.tasks)[0])
const longest = computed(() => longestTasks(props.result.tasks)[0])

function toPercent(points: number): number {
  return Math.round((points / props.result.max_points) * 100)
}

function duration(minutes: number): string {
  const whole = Math.round(minutes)
  const hours = Math.floor(whole / 60)
  const rest = whole % 60
  return [hours && `${hours} h`, (rest || !hours) && `${rest} min`].filter(Boolean).join(' ')
}

function names(topics: { name: string }[]): string {
  return topics.map((topic) => topic.name).join(', ')
}
</script>

<template>
  <div class="summary">
    <p>
      {{ exam }}, arkusz „{{ sheetTitle(result) }}”, oddany {{ day }}. Wynik to
      <strong>{{ points }} z {{ result.max_points }} punktów, czyli {{ percent }}%.</strong>
      {{ pass }} {{ time }}
    </p>

    <template v-if="full">
      <h3>Co już dobrze idzie</h3>
      <p>
        {{ full }} {{ plural(full, ['zadanie', 'zadania', 'zadań']) }} z
        {{ result.tasks.length }} na komplet punktów.
        <template v-if="strong.length">
          Bez żadnej straty: {{ names(strong.slice(0, 6))
          }}{{ strong.length > 6 ? ` i jeszcze ${strong.length - 6}` : '' }}.
        </template>
        <template v-if="quickest">
          Najsprawniej poszło zadanie {{ taskNumber(quickest) }} ({{ quickest.topic_name }}):
          {{ duration(quickest.seconds / 60) }} zamiast planowanych
          {{ duration(quickest.plan_seconds / 60) }}.
        </template>
      </p>
    </template>

    <template v-if="weak.length">
      <h3>Nad czym teraz pracować</h3>
      <p>
        Najwięcej punktów czeka w
        {{ weak.length === 1 ? 'temacie' : 'tematach' }}:
        {{ weak.map((topic) => `${topic.name} (${topic.lost} pkt)`).join(', ') }}. Po ich
        nadrobieniu byłoby {{ possible }} z {{ result.max_points }} punktów, czyli
        {{ toPercent(possible) }}%.
        <template v-if="longest">
          Najwięcej czasu zajęło zadanie {{ taskNumber(longest) }} ({{ longest.topic_name }}):
          {{ duration(longest.seconds / 60) }}.
        </template>
      </p>
    </template>
    <p v-else>Wszystkie zadania są zrobione na komplet punktów.</p>
  </div>
</template>

<style scoped>
.summary {
  display: grid;
  gap: 0.35rem;
  font-size: 1rem;
  line-height: 1.5;
}

.summary h3 {
  margin-top: 0.5rem;
  font-size: 1.0625rem;
  font-weight: 750;
}
</style>
