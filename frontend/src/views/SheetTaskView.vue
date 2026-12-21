<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import PracticeTask from '@/components/task/PracticeTask.vue'
import { loadTask, Rejected, type PracticeTask as Task } from '@/practice'

// Jedno zadanie z podsumowania arkusza do rozwiązania jeszcze raz. Bez przejść do innych zadań
// i tematów: stąd wraca się tylko do podsumowania.
const props = defineProps<{ exam: string; id: string; taskId: string }>()

const router = useRouter()
const task = ref<Task | null>(null)
const problem = ref('')
const offline = ref(false)
const summary = { name: 'sheet-result', params: { exam: props.exam, id: props.id } }

async function load() {
  problem.value = ''
  offline.value = false
  try {
    task.value = await loadTask(Number(props.taskId))
  } catch (error) {
    if (error instanceof Rejected && error.status === 401) {
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    if (error instanceof Rejected) problem.value = error.problems.join(' ')
    else offline.value = true
  }
}

onMounted(load)
</script>

<template>
  <div class="sheet-task">
    <header class="sheet-task__top app-bar">
      <RouterLink class="sheet-task__back" :to="summary">
        <AppIcon name="chevron-left" class="sheet-task__chevron" />
        Podsumowanie arkusza
      </RouterLink>
    </header>

    <main class="sheet-task__main">
      <ServerProblem v-if="offline" @retry="load" />
      <p v-else-if="problem" class="sheet-task__problem" role="alert">{{ problem }}</p>
      <PracticeTask
        v-else-if="task"
        :task="task"
        mode="cwiczenie"
        @next="router.push(summary)"
      />
    </main>
  </div>
</template>

<style scoped>
.sheet-task {
  min-height: 100svh;
}

.sheet-task__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.sheet-task__back {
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

.sheet-task__back:hover {
  background: var(--hairline);
}

.sheet-task__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.sheet-task__main {
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.sheet-task__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
