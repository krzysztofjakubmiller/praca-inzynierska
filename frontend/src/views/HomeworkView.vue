<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import HomeworkList from '@/components/homework/HomeworkList.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import { EXAMS } from '@/config/exams'
import { loadHomework, markHomeworkSeen, type Homework } from '@/homework'
import { Rejected } from '@/practice'
import { profile } from '@/profile'

const props = defineProps<{ exam: string }>()

const router = useRouter()
const examInfo = computed(() => EXAMS.find((item) => item.id === props.exam)!)
const works = ref<Homework[] | null>(null)
const offline = ref(false)

async function load() {
  offline.value = false
  try {
    works.value = await loadHomework()
  } catch (error) {
    if (error instanceof Rejected && error.status === 401) {
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    offline.value = true
    return
  }
  try {
    await markHomeworkSeen()
    if (profile.value) profile.value.new_homework = false
  } catch {
    // Bez zapisu kropka zostaje do następnego wejścia.
  }
}

onMounted(load)
</script>

<template>
  <div class="homework-page" :style="{ '--marker-fill': `var(--exam-${exam})` }">
    <header class="homework-page__top app-bar">
      <RouterLink class="homework-page__back" :to="`/${exam}`">
        <AppIcon name="chevron-left" class="homework-page__chevron" />
        <StationMarker :shape="examInfo.solid" class="homework-page__marker" />
        <span>{{ examInfo.name }}</span>
      </RouterLink>
    </header>

    <main class="homework-page__main">
      <h1 class="homework-page__title">Praca domowa</h1>
      <ServerProblem v-if="offline" @retry="load" />
      <p v-else-if="works && !works.length" class="homework-page__hint">
        Nie masz teraz nic zadanego.
      </p>
      <HomeworkList v-else-if="works" :works="works" />
    </main>
  </div>
</template>

<style scoped>
.homework-page {
  min-height: 100svh;
}

.homework-page__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.homework-page__back {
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

.homework-page__back:hover {
  background: var(--hairline);
}

.homework-page__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.homework-page__marker {
  font-size: 1.1rem;
}

.homework-page__main {
  display: grid;
  gap: 1.5rem;
  align-content: start;
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.homework-page__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
}

.homework-page__hint {
  color: var(--ink-soft);
}
</style>
