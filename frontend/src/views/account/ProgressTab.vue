<script setup lang="ts">
import { computed } from 'vue'
import NoDataYet from '@/components/profile/NoDataYet.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import ExamHeading from '@/components/stats/ExamHeading.vue'
import ProgressCharts from '@/components/stats/ProgressCharts.vue'
import type { Exam } from '@/config/exams'
import { myExams, profile } from '@/profile'
import { useStudentStats } from '@/stats/stats'

const props = defineProps<{ exam: Exam['id'] }>()

// Link do postępu drugiej matury widzi tylko uczeń, który ma bilety na obie.
const both = computed(() => myExams.value.length > 1)
const { stats, loaded, offline, load } = useStudentStats(() => props.exam)
</script>

<template>
  <div class="progress-tab">
    <ExamHeading :exam-id="exam" :other-route="both ? 'account-progress' : undefined" :level="2" />
    <RouterLink
      class="button button--quiet progress-tab__sheets"
      :to="{ name: 'sheet-stats', params: { exam } }"
    >
      Statystyki arkuszy
    </RouterLink>
    <ProgressCharts
      v-if="stats"
      :stats="stats"
      :target="profile?.target_percent ?? null"
      :limit="profile?.daily_review_limit ?? 20"
    />
    <ServerProblem v-else-if="offline" @retry="load" />
    <NoDataYet v-else-if="loaded" :exam-id="exam" />
  </div>
</template>

<style scoped>
.progress-tab {
  display: grid;
  gap: 1.5rem;
}

.progress-tab__sheets {
  justify-self: start;
}
</style>
