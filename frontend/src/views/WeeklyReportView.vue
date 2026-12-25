<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import WeekSummary from '@/components/weekly/WeekSummary.vue'
import { PRODUCT_NAME } from '@/config/product'
import { weekName, weeklyApi, type WeekReport } from '@/weekly'

const props = defineProps<{ reportKey: string }>()

const route = useRoute()
const report = ref<WeekReport | null>(null)
const problem = ref('')
const turnedOff = ref(false)

async function attempt(action: () => Promise<void>) {
  problem.value = ''
  try {
    await action()
  } catch (error) {
    problem.value = (error as Error).message
  }
}

onMounted(() =>
  attempt(async () => {
    report.value = await weeklyApi.report(props.reportKey)
    // Link „Nie chcę dostawać” z maila prowadzi od razu do przycisku na dole.
    if (route.hash === '#wylacz') {
      await nextTick()
      document.getElementById('wylacz')?.scrollIntoView()
    }
  }),
)

// Dopiero kliknięcie wyłącza maile, bo programy pocztowe same otwierają linki, żeby je sprawdzić.
function turnOff() {
  return attempt(async () => {
    await weeklyApi.turnOff(props.reportKey)
    turnedOff.value = true
  })
}
</script>

<template>
  <main class="weekly">
    <p class="weekly__brand">{{ PRODUCT_NAME }}</p>
    <template v-if="report">
      <header>
        <h1 class="weekly__title">Tydzień z&nbsp;matematyką</h1>
        <p class="weekly__week">{{ weekName(report) }}</p>
      </header>
      <WeekSummary :report="report" />
      <footer id="wylacz" class="weekly__footer">
        <p v-if="report.trial">
          To jest próba. W prawdziwym mailu w tym miejscu jest przycisk do wyłączenia maili.
        </p>
        <p v-else-if="turnedOff" role="status">
          Maile są wyłączone. Włączyć je można w ustawieniach konta ucznia.
        </p>
        <button v-else class="button button--quiet" type="button" @click="turnOff">
          Nie chcę dostawać tych maili
        </button>
      </footer>
    </template>
    <p v-else-if="!problem" role="status">Wczytuję podsumowanie…</p>
    <p v-if="problem" class="weekly__problem" role="alert">{{ problem }}</p>
  </main>
</template>

<style scoped>
.weekly {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1rem;
  max-width: 34rem;
  margin-inline: auto;
  padding: var(--gutter);
}

.weekly__brand {
  font-weight: 750;
}

.weekly__title {
  font-size: clamp(2.25rem, 1.8rem + 2vw, 3rem);
  font-weight: 800;
  font-stretch: 75%;
  line-height: 1;
}

.weekly__week {
  margin-top: 0.35rem;
  color: var(--ink-soft);
}

.weekly__footer {
  justify-self: center;
  padding-block: 0.5rem 1.5rem;
  text-align: center;
}

.weekly__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
