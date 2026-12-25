<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import SheetNumbers from '@/components/sheet/SheetNumbers.vue'
import SheetRoute from '@/components/sheet/SheetRoute.vue'
import StatCard from '@/components/stats/StatCard.vue'
import { EXAMS, type Exam } from '@/config/exams'
import { Rejected } from '@/practice'
import { profile } from '@/profile'
import { listSolvedSheets } from '@/sheets'
import { changeSentence } from '@/stats/sheetStats'
import { localToday, sheetScores, type SheetScore } from '@/stats/stats'

const props = defineProps<{ exam: Exam['id'] }>()

const router = useRouter()
const examInfo = computed(() => EXAMS.find((item) => item.id === props.exam)!)
const scores = ref<SheetScore[] | null>(null)
const offline = ref(false)
const target = computed(() => profile.value?.target_percent ?? null)

async function load() {
  offline.value = false
  try {
    scores.value = sheetScores(await listSolvedSheets(props.exam))
  } catch (error) {
    if (error instanceof Rejected && error.status === 401) {
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    offline.value = true
  }
}

onMounted(load)
</script>

<template>
  <div>
    <header class="sheet-stats__top app-bar">
      <RouterLink class="sheet-stats__back" :to="{ name: 'solved-sheets', params: { exam } }">
        <AppIcon name="chevron-left" class="sheet-stats__chevron" />
        Rozwiązane arkusze
      </RouterLink>
    </header>

    <main class="sheet-stats__main">
      <h1 class="sheet-stats__title">Statystyki arkuszy</h1>
      <p>{{ examInfo.name }}</p>

      <ServerProblem v-if="offline" @retry="load" />
      <p v-else-if="scores && !scores.length">
        Oddaj pierwszy arkusz, a zobaczysz tu swój wynik. Po drugim pokaże się też zmiana.
      </p>
      <template v-else-if="scores">
        <p v-if="scores.length > 1" class="sheet-stats__change">{{ changeSentence(scores) }}</p>
        <SheetNumbers :scores="scores" :target="target" :eighth-grade="exam === 'e8'" />
        <StatCard
          v-if="profile"
          v-slot="{ width }"
          title="Twoja trasa"
          note="W dół biegnie czas, w prawo rośnie wynik. Dotknij stacji, aby otworzyć arkusz."
        >
          <SheetRoute
            :scores="scores"
            :target="target"
            :exam-id="exam"
            :exam-date="profile.exam_dates[exam]"
            :today="localToday()"
            :width="width"
          />
        </StatCard>
      </template>
    </main>
  </div>
</template>

<style scoped>
.sheet-stats__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.sheet-stats__back {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  min-height: 2.75rem;
  font-weight: 700;
  text-decoration: none;
}

.sheet-stats__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.sheet-stats__main {
  display: grid;
  gap: 1rem;
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.sheet-stats__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
}

.sheet-stats__change {
  font-size: 1.125rem;
  font-weight: 650;
}
</style>
