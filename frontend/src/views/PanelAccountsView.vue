<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import { EXAMS } from '@/config/exams'
import { panelApi, type AccountSummary } from '@/panel/api'
import { useProblems } from '@/panel/format'
import '@/assets/panel.css'

const { problems, run } = useProblems()

const accounts = ref<AccountSummary[]>([])
const order = ref<'last_active' | 'ai_cost' | 'ai_questions' | 'solutions'>('last_active')

onMounted(() =>
  run(async () => {
    accounts.value = await panelApi.accounts()
  }),
)

// Daty przychodzą w jednym formacie, więc da się je porównywać jak tekst.
const sorted = computed(() =>
  [...accounts.value].sort((a, b) => {
    const [first, second] = [a[order.value] ?? '', b[order.value] ?? '']
    return first < second ? 1 : first > second ? -1 : 0
  }),
)

function sum(field: 'ai_cost' | 'ai_recent_cost' | 'ai_questions') {
  return accounts.value.reduce((total, account) => total + account[field], 0)
}

function dollars(cost: number) {
  return `${cost.toLocaleString('pl-PL', { minimumFractionDigits: 3, maximumFractionDigits: 3 })} $`
}

function day(moment: string | null) {
  return moment ? new Date(moment).toLocaleDateString('pl-PL', { dateStyle: 'medium' }) : 'nigdy'
}

function percent(part: number, whole: number) {
  return whole ? `${Math.round((100 * part) / whole)}%` : 'brak'
}

function details(account: AccountSummary): { title: string; rows: [string, string | number][] }[] {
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
        ['Logowanie', account.google ? 'Google' : 'hasło'],
        ['Egzamin', exams.length ? `${exams.join(', ')} ${account.exam_year}` : 'nie wybrano'],
        ['Cel', account.target_percent ? `${account.target_percent}%` : 'brak'],
        ['Korepetytor', account.tutor ?? 'brak'],
        ['Rola', roles.filter(Boolean).join(', ') || 'uczeń'],
      ],
    },
  ]
}
</script>

<template>
  <main class="panel">
    <PanelTabs />

    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>

    <section class="panel__card">
      <h2>Konta ({{ accounts.length }})</h2>
      <p>
        AI razem: <strong>{{ dollars(sum('ai_cost')) }}</strong
        >, ostatnie 30 dni: <strong>{{ dollars(sum('ai_recent_cost')) }}</strong
        >, pytania: <strong>{{ sum('ai_questions') }}</strong>
      </p>
      <label>
        Kolejność
        <select v-model="order">
          <option value="last_active">ostatnio aktywne</option>
          <option value="ai_cost">koszt AI</option>
          <option value="ai_questions">liczba pytań</option>
          <option value="solutions">liczba rozwiązań</option>
        </select>
      </label>

      <details v-for="account in sorted" :key="account.id" class="account">
        <summary class="account__summary">
          <strong class="account__name">{{ account.label }}</strong>
          <span>AI {{ dollars(account.ai_cost) }}</span>
          <span>pytania: {{ account.ai_questions }}</span>
          <span>rozwiązania: {{ account.solutions }}</span>
          <span>ostatnio: {{ day(account.last_active) }}</span>
        </summary>
        <div class="account__groups">
          <section v-for="group in details(account)" :key="group.title">
            <h3 class="account__title">{{ group.title }}</h3>
            <dl class="account__rows">
              <div v-for="[name, value] in group.rows" :key="name" class="account__row">
                <dt>{{ name }}</dt>
                <dd>{{ value }}</dd>
              </div>
            </dl>
          </section>
        </div>
      </details>
    </section>
  </main>
</template>

<style scoped>
.account {
  border-top: 1px solid var(--hairline);
}

.account__summary {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1.25rem;
  padding-block: 0.75rem;
  color: var(--ink-soft);
  cursor: pointer;
}

/* Układ flex zabiera strzałkę, którą przeglądarka pokazuje przy rozwijanym wierszu. */
.account__summary::before {
  content: '+';
  width: 0.75rem;
  color: var(--ink);
  font-weight: 700;
}

.account[open] .account__summary::before {
  content: '−';
}

.account__name {
  flex: 1 1 calc(100% - 3rem);
  color: var(--ink);
  overflow-wrap: anywhere;
}

.account__groups {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(17rem, 100%), 1fr));
  gap: 1.25rem 2rem;
  padding-block: 0.25rem 1.25rem;
}

.account__title {
  margin-bottom: 0.25rem;
  font-size: 1rem;
  font-weight: 700;
}

.account__rows {
  margin: 0;
}

.account__row {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  padding-block: 0.3rem;
  border-bottom: 1px solid var(--hairline);
}

.account__row dt {
  color: var(--ink-soft);
}

.account__row dd {
  margin: 0;
  font-weight: 650;
  text-align: right;
  overflow-wrap: anywhere;
}
</style>
