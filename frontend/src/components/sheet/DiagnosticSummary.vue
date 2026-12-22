<script setup lang="ts">
import { computed } from 'vue'
import TaskStatement from '@/components/sheet/TaskStatement.vue'
import type { Exam } from '@/config/exams'
import { EXAM_POINTS, summary, topicName, type TopicResult } from '@/diagnostic'
import type { TopicMap } from '@/maps/types'
import type { PracticeTask } from '@/practice'
import { profile } from '@/profile'

const props = defineProps<{
  exam: Exam['id']
  map: TopicMap
  tasks: PracticeTask[]
  answers: string[]
  results: TopicResult[]
}>()

defineEmits<{ again: [] }>()

const text = computed(() => summary(props.results, props.map))
const right = computed(() => props.results.filter((item) => item.result === 'dobrze').length)
const RESULT_NAMES = { dobrze: 'Dobrze', zle: 'Źle', 'nie-wiem': 'Nie wiem' }

const next = computed(() => {
  if (!profile.value) return { label: 'Załóż konto', to: { name: 'register' } }
  if (!profile.value.exams.includes(props.exam)) {
    return { label: 'Odbierz bilet', to: { name: 'payment' } }
  }
  const start = text.value.start
  if (!start) return { label: 'Arkusze CKE', to: { name: 'sheets', params: { exam: props.exam } } }
  return {
    label: `Zacznij: ${start.name}`,
    to: { name: 'practice-topic', params: { exam: props.exam, topic: start.id } },
  }
})
</script>

<template>
  <div class="diagnostic-summary">
    <section class="diagnostic-summary__card" aria-labelledby="diagnostic-score">
      <h2 id="diagnostic-score" class="diagnostic-summary__score">
        {{ right }} z {{ results.length }}
      </h2>
      <p v-if="text.good"><strong>Dobrze ci idzie:</strong> {{ text.good }}.</p>
      <p v-if="text.wrong"><strong>Do poprawy:</strong> {{ text.wrong }}.</p>
      <p v-if="text.unknown"><strong>Jeszcze przed tobą:</strong> {{ text.unknown }}.</p>
      <p v-if="text.start">
        Do zdobycia jest tu około {{ text.points }} z {{ EXAM_POINTS[exam] }} punktów na egzaminie.
        Zacznij od tematu, który jest najwcześniej na mapie: <strong>{{ text.start.name }}</strong
        >.
      </p>
      <p v-else>Wszystko dobrze. Teraz sprawdź się na całym arkuszu CKE.</p>
      <p class="diagnostic-summary__note">
        Z każdego tematu było jedno zadanie, więc to wskazówka, a nie ocena.
      </p>
      <div class="diagnostic-summary__actions">
        <RouterLink class="button" :to="next.to">{{ next.label }}</RouterLink>
        <button type="button" class="button button--quiet" @click="$emit('again')">
          Rozwiąż jeszcze raz
        </button>
      </div>
    </section>

    <section aria-labelledby="diagnostic-tasks">
      <h2 id="diagnostic-tasks" class="diagnostic-summary__heading">Zadania i odpowiedzi</h2>
      <ol class="diagnostic-summary__tasks">
        <li v-for="(item, index) in results" :key="item.topic">
          <details class="diagnostic-summary__task">
            <summary>
              <span>{{ index + 1 }}. {{ topicName(map, item.topic) }}</span>
              <span
                class="diagnostic-summary__result"
                :class="`diagnostic-summary__result--${item.result}`"
                >{{ RESULT_NAMES[item.result] }}</span
              >
            </summary>
            <div class="diagnostic-summary__statement">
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
    </section>
  </div>
</template>

<style scoped>
.diagnostic-summary {
  display: grid;
  gap: 2rem;
}

.diagnostic-summary__card {
  display: grid;
  gap: 0.75rem;
  padding: clamp(1.25rem, 1rem + 1vw, 1.75rem);
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.diagnostic-summary__score {
  font-size: 2.5rem;
  font-weight: 800;
  font-stretch: 76%;
  line-height: 1;
}

.diagnostic-summary__note {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.diagnostic-summary__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-top: 0.5rem;
}

.diagnostic-summary__heading {
  margin-bottom: 0.75rem;
  font-size: 1.25rem;
  font-weight: 750;
}

.diagnostic-summary__tasks {
  display: grid;
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.diagnostic-summary__task {
  border-radius: 0.8rem;
  background: var(--surface);
}

.diagnostic-summary__task summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  min-height: 3rem;
  padding: 0.5rem 1rem;
  font-weight: 600;
  cursor: pointer;
}

.diagnostic-summary__result {
  flex-shrink: 0;
  color: var(--ink-soft);
}

.diagnostic-summary__result--dobrze {
  color: var(--correct);
}

.diagnostic-summary__result--zle {
  color: var(--danger);
}

.diagnostic-summary__statement {
  display: grid;
  gap: 1rem;
  padding: 0.5rem 1rem 1.25rem;
}
</style>
