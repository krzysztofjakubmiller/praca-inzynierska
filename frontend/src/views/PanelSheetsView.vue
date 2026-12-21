<script setup lang="ts">
import { onMounted, ref } from 'vue'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import { panelApi, type SheetAttempt } from '@/panel/api'
import { useProblems } from '@/panel/format'
import { formatTime, sheetTitle } from '@/sheets'
import '@/assets/panel.css'

const EXAMS: Record<string, string> = {
  'matura-podstawowa': 'podstawa',
  'matura-rozszerzona': 'rozszerzenie',
  e8: 'E8',
}

const { problems, run } = useProblems()
const attempts = ref<SheetAttempt[]>([])

onMounted(() =>
  run(async () => {
    attempts.value = await panelApi.sheetAttempts()
  }),
)

function when(moment: string) {
  return new Date(moment).toLocaleString('pl-PL', { dateStyle: 'short', timeStyle: 'short' })
}
</script>

<template>
  <main class="panel">
    <PanelTabs />

    <div class="sheets__links">
      <RouterLink class="button" :to="{ name: 'panel-progress' }">Zobacz postęp</RouterLink>
      <RouterLink class="button button--quiet" :to="{ name: 'panel-sheet-compositions' }">
        Składaj arkusze
      </RouterLink>
    </div>

    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>

    <section class="panel__card">
      <h2>Oddane arkusze ({{ attempts.length }})</h2>

      <div v-if="attempts.length" class="attempts__scroll">
        <table class="attempts">
          <thead>
            <tr>
              <th>Arkusz</th>
              <th>Egzamin</th>
              <th>Uczeń</th>
              <th>Oddany</th>
              <th>Wynik</th>
              <th>Czas</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="attempt in attempts" :key="attempt.id">
              <td>
                <RouterLink :to="{ name: 'panel-sheet', params: { id: attempt.id } }">
                  {{ sheetTitle(attempt) }}
                </RouterLink>
              </td>
              <td>{{ EXAMS[attempt.exam] ?? attempt.exam }}</td>
              <td>{{ attempt.student }}</td>
              <td>{{ when(attempt.finished_at) }}</td>
              <td>{{ attempt.points }}/{{ attempt.max_points }} pkt</td>
              <td>{{ formatTime(attempt.used_seconds) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else>Nikt jeszcze nie oddał arkusza.</p>
    </section>
  </main>
</template>

<style scoped>
.sheets__links {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.attempts__scroll {
  overflow-x: auto;
}

.attempts {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
}

.attempts th,
.attempts td {
  padding: 0.55rem 0.6rem;
  border-bottom: 1px solid var(--hairline);
  text-align: left;
  white-space: nowrap;
}

.attempts th {
  color: var(--ink-soft);
  font-weight: 650;
}

.attempts td:nth-child(n + 5) {
  font-variant-numeric: tabular-nums;
}
</style>
