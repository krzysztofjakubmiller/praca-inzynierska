<script setup lang="ts">
import { computed } from 'vue'
import type { AiUsage } from '@/panel/api'
import { AI_KINDS, dollars } from '@/panel/format'

const props = defineProps<{ usage: AiUsage }>()

const total = computed(() => ({
  requests: props.usage.kinds.reduce((sum, row) => sum + row.requests, 0),
  cost: props.usage.kinds.reduce((sum, row) => sum + row.cost, 0),
}))

function perThousand(row: { cost: number; requests: number }) {
  return `${((1000 * row.cost) / row.requests).toLocaleString('pl-PL', { maximumFractionDigits: 2 })} $`
}

function day(date: string) {
  return new Date(date).toLocaleDateString('pl-PL', { day: 'numeric', month: 'short' })
}
</script>

<template>
  <p v-if="!usage.kinds.length">AI nie było jeszcze używane.</p>
  <div v-else class="usage__scroll">
    <table class="usage">
      <caption>
        Na co poszły pieniądze
      </caption>
      <thead>
        <tr>
          <th>Rodzaj</th>
          <th>Liczba</th>
          <th>Koszt</th>
          <th>Za 1000</th>
          <th>Tokeny wysłane</th>
          <th>Tokeny odebrane</th>
          <th>Czekanie</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in usage.kinds" :key="row.kind">
          <td>{{ AI_KINDS[row.kind] }}</td>
          <td>{{ row.requests }}</td>
          <td>{{ dollars(row.cost) }}</td>
          <td>{{ perThousand(row) }}</td>
          <td>{{ row.input_tokens.toLocaleString('pl-PL') }}</td>
          <td>{{ row.output_tokens.toLocaleString('pl-PL') }}</td>
          <td>{{ Math.round(row.seconds) }} s</td>
        </tr>
      </tbody>
      <tfoot>
        <tr>
          <td>Razem</td>
          <td>{{ total.requests }}</td>
          <td>{{ dollars(total.cost) }}</td>
          <td>{{ perThousand(total) }}</td>
          <td colspan="3" />
        </tr>
      </tfoot>
    </table>
  </div>

  <div v-if="usage.days.length" class="usage__scroll usage__scroll--days">
    <table class="usage">
      <caption>
        Dzień po dniu
      </caption>
      <thead>
        <tr>
          <th>Dzień</th>
          <th>Zadania</th>
          <th>Punkty</th>
          <th>Użycia AI</th>
          <th>Koszt AI</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in usage.days" :key="row.day">
          <td>{{ day(row.day) }}</td>
          <td>{{ row.solutions }}</td>
          <td>{{ row.points }}/{{ row.max_points }}</td>
          <td>{{ row.requests }}</td>
          <td>{{ dollars(row.cost) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.usage__scroll {
  overflow: auto;
}

.usage__scroll--days {
  max-height: 24rem;
}

.usage {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
  font-variant-numeric: tabular-nums;
}

.usage caption {
  padding-bottom: 0.35rem;
  font-size: 1rem;
  font-weight: 700;
  text-align: left;
}

.usage th,
.usage td {
  padding: 0.5rem 0.75rem 0.5rem 0;
  border-bottom: 1px solid var(--hairline);
  text-align: right;
  white-space: nowrap;
}

.usage th:first-child,
.usage td:first-child {
  text-align: left;
}

.usage th {
  color: var(--ink-soft);
  font-weight: 650;
}

.usage tfoot {
  font-weight: 700;
}
</style>
