<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import AiUsage from '@/components/panel/AiUsage.vue'
import SolvedTasks from '@/components/panel/SolvedTasks.vue'
import MathText from '@/components/task/MathText.vue'
import TutorText from '@/components/task/TutorText.vue'
import { EXAMS } from '@/config/exams'
import WeekSummary from '@/components/weekly/WeekSummary.vue'
import type { AccountDetails, AiRequestRow } from '@/panel/api'
import { AI_KINDS, dollars, when } from '@/panel/format'
import type { Feedback } from '@/practice'
import { sheetTitle, taskNumber } from '@/sheets'
import { weekName } from '@/weekly'

// Wszystkie zapisane dane jednego konta. Panel i strona ucznia u korepetytora pobierają je spod
// różnych adresów.
const props = defineProps<{
  accountId: number
  load: (id: number) => Promise<AccountDetails>
  /** Tylko w panelu: próbny mail z podsumowaniem tygodnia do zalogowanego administratora. */
  sendTrial?: (id: number) => Promise<{ email: string }>
}>()

const FEEDBACK: Record<Feedback, string> = {
  'zgadzam-sie': 'uczeń zgadza się z oceną',
  'nie-zgadzam-sie': 'uczeń nie zgadza się z oceną',
  pomoglo: 'uczniowi pomogło',
  'nie-pomoglo': 'uczniowi nie pomogło',
}

const data = ref<AccountDetails | null>(null)
const problem = ref('')
const trial = ref('')
const sendingTrial = ref(false)

onMounted(async () => {
  try {
    data.value = await props.load(props.accountId)
  } catch (error) {
    problem.value = (error as Error).message
  }
})

async function trialMail() {
  sendingTrial.value = true
  trial.value = ''
  try {
    trial.value = `Wysłano na ${(await props.sendTrial!(props.accountId)).email}.`
  } catch (error) {
    trial.value = (error as Error).message
  } finally {
    sendingTrial.value = false
  }
}

function day(moment: string) {
  return new Date(moment).toLocaleDateString('pl-PL', { dateStyle: 'medium' })
}

function percent(part: number, whole: number) {
  return whole ? `${Math.round((100 * part) / whole)}%` : 'brak'
}

function about(request: AiRequestRow) {
  if (!request.task) return `zadanie z notatki ${request.exercise_key}`
  return `${sheetTitle(request.task)}, zad. ${taskNumber(request.task)}`
}

const groups = computed<{ title: string; rows: [string, string | number][] }[]>(() => {
  if (!data.value) return []
  const account = data.value.summary
  const exams = EXAMS.filter((exam) => account.exams.includes(exam.id)).map((exam) => exam.name)
  const roles = [account.is_admin && 'administrator', account.is_tutor && 'korepetytor']
  return [
    {
      title: 'AI',
      rows: [
        ['Koszt razem', dollars(account.ai_cost)],
        ['Koszt z ostatnich 30 dni', dollars(account.ai_recent_cost)],
        ['Pytania do Konduktora', account.ai_questions],
        ['Pokazane rozwiązania', account.ai_shown_solutions],
        ['Ocenione rozwiązania', account.ai_grades],
        ['Oceny trudności', account.ai_ratings],
        ['Reakcje: pomogło', account.ai_good_feedback],
        ['Reakcje: nie pomogło', account.ai_bad_feedback],
        ['Briefy dla korepetytora', account.briefs],
        ['Koszt briefów', dollars(account.brief_cost)],
      ],
    },
    {
      title: 'Nauka',
      rows: [
        ['Rozwiązania', account.solutions],
        ['Rozwiązania z ostatnich 30 dni', account.recent_solutions],
        ['Różne zadania', account.tasks],
        ['Zdobyte punkty', percent(account.points, account.max_points)],
        ['Arkusze oddane', `${account.sheets_finished} z ${account.sheets_started} zaczętych`],
        ['Zadania z notatek', `${account.exercises_correct} dobrze z ${account.exercises}`],
        ['Zadania w powtórkach', account.review_cards],
        ['Prace domowe', account.homework],
      ],
    },
    {
      title: 'Konto',
      rows: [
        ['Założone', day(account.created_at)],
        ['Ostatnio aktywne', account.last_active ? when(account.last_active) : 'nigdy'],
        ['Logowanie', account.google ? 'Google' : 'hasło'],
        ['Egzamin', exams.length ? `${exams.join(', ')} ${account.exam_year}` : 'nie wybrano'],
        ['Cel', account.target_percent ? `${account.target_percent}%` : 'brak'],
        ['Korepetytor', account.tutor ?? 'brak'],
        ['Rola', roles.filter(Boolean).join(', ') || 'uczeń'],
      ],
    },
  ]
})
</script>

<template>
  <p v-if="problem" role="alert">{{ problem }}</p>
  <p v-else-if="!data" role="status">Wczytuję dane…</p>
  <div v-else class="data">
    <div class="data__groups">
      <section v-for="group in groups" :key="group.title">
        <h3 class="data__title">{{ group.title }}</h3>
        <dl class="data__rows">
          <div v-for="[name, value] in group.rows" :key="name" class="data__row">
            <dt>{{ name }}</dt>
            <dd>{{ value }}</dd>
          </div>
        </dl>
      </section>
    </div>

    <AiUsage :usage="data" />

    <section v-if="sendTrial" class="data__trial">
      <h3 class="data__title">Cotygodniowy mail</h3>
      <p>Próba z ostatnich siedmiu dni tego konta. Uczeń i rodzic nic nie dostaną.</p>
      <button
        class="button button--quiet"
        type="button"
        :disabled="sendingTrial"
        @click="trialMail"
      >
        {{ sendingTrial ? 'Wysyłam…' : 'Wyślij próbny mail do mnie' }}
      </button>
      <p v-if="trial" role="status">{{ trial }}</p>
    </section>

    <details v-if="data.weeks.length">
      <summary class="data__more">Podsumowania tygodni ({{ data.weeks.length }})</summary>
      <details v-for="week in data.weeks" :key="week.last_day">
        <summary class="data__more">{{ weekName(week) }}</summary>
        <WeekSummary :report="week" />
      </details>
    </details>

    <details v-if="data.requests.length">
      <summary class="data__more">Zapytania do AI z treścią ({{ data.requests.length }})</summary>
      <article v-for="request in data.requests" :key="request.id" class="data__request">
        <p class="data__head">
          <strong>{{ AI_KINDS[request.kind] }}</strong>
          <span>{{ dollars(request.cost ?? 0) }}</span>
        </p>
        <p>{{ about(request) }}</p>
        <p v-if="request.photo">Uczeń dołączył zdjęcie albo tablicę.</p>
        <p v-if="request.text">Uczeń: <MathText :text="request.text" /></p>
        <div>Konduktor: <TutorText :text="request.reply" /></div>
        <p v-if="request.feedback">
          Reakcja: {{ FEEDBACK[request.feedback] }}
          <template v-if="request.feedback_comment">({{ request.feedback_comment }})</template>
        </p>
        <p class="data__when">
          {{ when(request.created_at) }} · {{ request.model }} · {{ request.input_tokens }} +
          {{ request.output_tokens }} tokenów · {{ Math.round(request.seconds) }} s
        </p>
      </article>
    </details>

    <details v-if="data.solutions.length">
      <summary class="data__more">Rozwiązane zadania ({{ data.solutions.length }})</summary>
      <SolvedTasks :tasks="data.solutions" />
    </details>
  </div>
</template>

<style scoped>
.data {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.25rem;
  padding-block: 0.25rem 1.25rem;
}

.data__groups {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(17rem, 100%), 1fr));
  gap: 1.25rem 2rem;
}

.data__title {
  margin-bottom: 0.25rem;
  font-size: 1rem;
  font-weight: 700;
}

.data__rows {
  margin: 0;
}

.data__row,
.data__head {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}

.data__row {
  padding-block: 0.3rem;
  border-bottom: 1px solid var(--hairline);
}

.data__row dt {
  color: var(--ink-soft);
}

.data__row dd {
  margin: 0;
  font-weight: 650;
  text-align: right;
  overflow-wrap: anywhere;
}

.data__trial {
  display: grid;
  gap: 0.5rem;
  justify-items: start;
}

.data__more {
  padding-block: 0.75rem;
  font-weight: 700;
  cursor: pointer;
}

.data__request {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.35rem;
  padding-block: 0.75rem;
  border-top: 1px solid var(--hairline);
  overflow-wrap: anywhere;
}

.data__when {
  color: var(--ink-soft);
  font-size: 0.9rem;
}
</style>
