<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import SheetTabs from '@/components/sheet/SheetTabs.vue'
import { EXAMS } from '@/config/exams'
import { Rejected } from '@/practice'
import { formatTime, listSolvedSheets, sheetTitle, type SolvedSheet } from '@/sheets'

const props = defineProps<{ exam: string }>()

const router = useRouter()
const examInfo = computed(() => EXAMS.find((item) => item.id === props.exam)!)
const sheets = ref<SolvedSheet[] | null>(null)
const offline = ref(false)

async function load() {
  offline.value = false
  try {
    sheets.value = await listSolvedSheets(props.exam)
  } catch (error) {
    if (error instanceof Rejected && error.status === 401) {
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    offline.value = true
  }
}

function percent(sheet: SolvedSheet) {
  return Math.round((100 * sheet.points) / sheet.max_points)
}

function day(moment: string) {
  return new Date(moment).toLocaleDateString('pl-PL', { dateStyle: 'long' })
}

onMounted(load)
</script>

<template>
  <div class="solved" :style="{ '--marker-fill': `var(--exam-${exam})` }">
    <header class="solved__top app-bar">
      <RouterLink class="solved__back" :to="`/${exam}`">
        <AppIcon name="chevron-left" class="solved__chevron" />
        <StationMarker :shape="examInfo.solid" class="solved__marker" />
        <span>{{ examInfo.name }}</span>
      </RouterLink>
    </header>

    <main class="solved__main">
      <SheetTabs :exam="exam" />
      <h1 class="solved__title">Rozwiązane arkusze</h1>

      <ServerProblem v-if="offline" @retry="load" />
      <p v-else-if="sheets && !sheets.length" class="solved__hint">
        Nie masz jeszcze oddanych arkuszy. Po oddaniu pierwszego znajdziesz tu jego podsumowanie.
      </p>
      <template v-else-if="sheets">
        <RouterLink class="button solved__stats" :to="{ name: 'sheet-stats', params: { exam } }">
          Statystyki
        </RouterLink>
        <p class="solved__hint">
          Wybierz arkusz, aby zobaczyć podsumowanie: wykresy, czasy, klucz odpowiedzi i wydruk.
        </p>
        <ul class="solved__list">
          <li v-for="sheet in sheets" :key="sheet.id">
            <RouterLink
              class="solved__sheet"
              :to="{ name: 'sheet-result', params: { exam, id: sheet.id } }"
            >
              <span class="solved__name">{{ sheetTitle(sheet) }}</span>
              <span class="solved__percent">{{ percent(sheet) }}%</span>
              <span class="solved__hint">
                {{ day(sheet.finished_at) }} · {{ sheet.points }} z {{ sheet.max_points }} pkt ·
                czas {{ formatTime(sheet.used_seconds) }}
              </span>
              <span class="solved__track">
                <span class="solved__bar" :style="{ width: `${percent(sheet)}%` }" />
              </span>
            </RouterLink>
          </li>
        </ul>
      </template>
    </main>
  </div>
</template>

<style scoped>
.solved {
  min-height: 100svh;
}

.solved__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.solved__back {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  min-height: 2.75rem;
  margin-left: -0.5rem;
  padding: 0 0.875rem 0 0.25rem;
  border-radius: 999px;
  font-size: 1.0625rem;
  font-weight: 700;
  text-decoration: none;
}

.solved__back:hover {
  background: var(--hairline);
}

.solved__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.solved__marker {
  font-size: 1.1rem;
}

.solved__main {
  display: grid;
  gap: 1rem;
  align-content: start;
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.solved__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
}

.solved__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.solved__stats {
  justify-self: start;
}

.solved__list {
  display: grid;
  gap: 0.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.solved__sheet {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.35rem 1rem;
  align-items: baseline;
  padding: 1.25rem 1.5rem;
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
  text-decoration: none;
}

.solved__sheet:hover .solved__name {
  text-decoration: underline;
  text-underline-offset: 0.2em;
}

.solved__name {
  font-size: 1.25rem;
  font-weight: 750;
  overflow-wrap: anywhere;
}

.solved__percent {
  font-size: 1.5rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}

.solved__sheet .solved__hint,
.solved__track {
  grid-column: 1 / -1;
}

.solved__track {
  height: 0.5rem;
  margin-top: 0.4rem;
  border-radius: 999px;
  background: var(--track);
  overflow: hidden;
}

.solved__bar {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--marker-fill);
}
</style>
