<script setup lang="ts">
import { taskNumber, taskSource, type TopicTasks } from '@/practice'

defineProps<{ exam: string; topic: TopicTasks }>()
const chosen = defineModel<number[]>({ required: true })
</script>

<template>
  <fieldset class="picker">
    <legend>Zadania (wybrane: {{ chosen.length }})</legend>
    <div v-for="task in topic.tasks" :key="task.id" class="picker__task">
      <label>
        <input v-model="chosen" type="checkbox" :value="task.id" />
        <strong>{{ taskNumber(topic.topic.number, task.number_in_topic) }}</strong>
        <span>{{ taskSource(task) }} · {{ task.max_points }} pkt</span>
      </label>
      <RouterLink
        :to="{ name: 'practice-task', params: { exam, topic: topic.topic.code, taskId: task.id } }"
        target="_blank"
        :aria-label="`Podgląd zadania ${taskNumber(topic.topic.number, task.number_in_topic)}`"
      >
        Podgląd
      </RouterLink>
    </div>
  </fieldset>
</template>

<style scoped>
.picker {
  min-width: 0;
  max-height: 20rem;
  margin: 0;
  padding: 0 0.25rem 0 0;
  border: 0;
  overflow-y: auto;
}

.picker legend {
  margin-bottom: 0.35rem;
  font-weight: 600;
}

.picker__task {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  min-height: 2.75rem;
  border-bottom: 1px solid var(--hairline);
}

.picker__task label {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 0.5rem;
  min-height: inherit;
  cursor: pointer;
}
</style>
