<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import AccountData from '@/components/panel/AccountData.vue'
import AiUsage from '@/components/panel/AiUsage.vue'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import { panelApi, type AccountSummary, type AiUsage as Usage } from '@/panel/api'
import { dollars, useProblems } from '@/panel/format'
import '@/assets/panel.css'

const { problems, run } = useProblems()

const accounts = ref<AccountSummary[]>([])
const usage = ref<Usage | null>(null)
// Dane konta wczytują się dopiero po jego rozwinięciu.
const opened = ref<number[]>([])
const order = ref<'last_active' | 'ai_cost' | 'ai_questions' | 'solutions'>('last_active')

onMounted(() =>
  run(async () => {
    const [rows, everyone] = await Promise.all([panelApi.accounts(), panelApi.aiUsage()])
    accounts.value = rows
    usage.value = everyone
  }),
)

// Daty przychodzą w jednym formacie, więc da się je porównywać jak tekst.
const sorted = computed(() =>
  [...accounts.value].sort((a, b) => {
    const [first, second] = [a[order.value] ?? '', b[order.value] ?? '']
    return first < second ? 1 : first > second ? -1 : 0
  }),
)

const recentCost = computed(() =>
  accounts.value.reduce((total, account) => total + account.ai_recent_cost, 0),
)

function day(moment: string | null) {
  return moment ? new Date(moment).toLocaleDateString('pl-PL', { dateStyle: 'medium' }) : 'nigdy'
}
</script>

<template>
  <main class="panel">
    <PanelTabs />

    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>

    <section v-if="usage" class="panel__card">
      <h2>Zużycie AI, wszyscy razem</h2>
      <p>
        Ostatnie 30 dni: <strong>{{ dollars(recentCost) }}</strong>
      </p>
      <AiUsage :usage="usage" />
    </section>

    <section class="panel__card">
      <h2>Konta ({{ accounts.length }})</h2>
      <label>
        Kolejność
        <select v-model="order">
          <option value="last_active">ostatnio aktywne</option>
          <option value="ai_cost">koszt AI</option>
          <option value="ai_questions">liczba pytań</option>
          <option value="solutions">liczba rozwiązań</option>
        </select>
      </label>

      <details
        v-for="account in sorted"
        :key="account.id"
        class="account"
        @toggle.once="opened.push(account.id)"
      >
        <summary class="account__summary">
          <strong class="account__name">{{ account.label }}</strong>
          <span>AI {{ dollars(account.ai_cost) }}</span>
          <span>pytania: {{ account.ai_questions }}</span>
          <span>rozwiązania: {{ account.solutions }}</span>
          <span>ostatnio: {{ day(account.last_active) }}</span>
        </summary>
        <AccountData
          v-if="opened.includes(account.id)"
          :account-id="account.id"
          :load="panelApi.accountData"
          :send-trial="panelApi.sendWeeklyTrial"
        />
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
</style>
