<script setup lang="ts">
import { onMounted, ref } from 'vue'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import SheetReport from '@/components/sheet/SheetReport.vue'
import { panelApi } from '@/panel/api'
import { useProblems } from '@/panel/format'
import type { SheetResult } from '@/sheets'
import '@/assets/panel.css'

const props = defineProps<{ id: string }>()

const { problems, run } = useProblems()
const result = ref<(SheetResult & { student: string }) | null>(null)

onMounted(() =>
  run(async () => {
    result.value = await panelApi.sheetAttempt(Number(props.id))
  }),
)

function saveAdminPoints(taskId: number, points: number | null) {
  return panelApi.saveAdminPoints(Number(props.id), taskId, points)
}
</script>

<template>
  <main class="panel">
    <PanelTabs />

    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>

    <div v-if="result" class="attempt">
      <p>
        <RouterLink :to="{ name: 'panel-sheets' }">Arkusze uczniów</RouterLink>
        · {{ result.student }}
      </p>
      <SheetReport :result="result" :mine="false" :save-points="saveAdminPoints">
        <template #task="{ task }">
          <RouterLink
            class="attempt__link"
            :to="{ name: 'panel-task', params: { id: task.task_id } }"
          >
            Zadanie w panelu
          </RouterLink>
        </template>
      </SheetReport>
    </div>
  </main>
</template>

<style scoped>
.attempt {
  display: grid;
  gap: 1rem;
  width: 100%;
  max-width: 48rem;
  margin-inline: auto;
}

.attempt__link {
  justify-self: start;
  font-size: 0.9375rem;
  font-weight: 650;
}
</style>
