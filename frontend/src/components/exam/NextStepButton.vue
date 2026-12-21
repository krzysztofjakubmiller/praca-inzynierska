<script setup lang="ts">
import { computed } from 'vue'
import { nextStep, type DiagnosticSheets } from '@/maps/nextStep'
import type { MapProgress, TopicMap } from '@/maps/types'
import { TASK_FORMS, plural } from '@/utils/plural'
import { shortCount } from '@/utils/shortCount'

const props = defineProps<{
  map: TopicMap
  progress?: MapProgress<string>
  sheets: DiagnosticSheets
}>()

// Arkuszy jeszcze nie ma, więc arkusz diagnostyczny prowadzi do strony „Wkrótce”.
const text = computed(() => {
  const step = nextStep(props.map, props.progress, props.sheets)
  if (step.kind === 'diagnostic') {
    const label = step.first ? 'Arkusz diagnostyczny' : 'Kolejny arkusz diagnostyczny'
    return { label, spoken: label, to: { name: 'coming-soon' } }
  }
  if (step.kind === 'reviews') {
    return {
      label: `Powtórki · ${shortCount(step.count)}`,
      spoken: `Powtórki, ${step.count} ${plural(step.count, TASK_FORMS)}`,
      to: { name: 'reviews', params: { exam: props.map.examId } },
    }
  }
  const station = props.map.graph.stations[step.stationId]!
  const verb = props.progress?.lastStation ? 'Kontynuuj' : 'Zacznij'
  return {
    label: `${verb} · ${station.shortName ?? station.name}`,
    spoken: `${verb} temat ${station.name}`,
    to: { name: 'practice-topic', params: { exam: props.map.examId, topic: step.stationId } },
  }
})
</script>

<template>
  <RouterLink class="button next-step" :to="text.to" :aria-label="text.spoken">
    <span class="next-step__label">{{ text.label }}</span>
  </RouterLink>
</template>

<style scoped>
.next-step {
  max-width: 100%;
}

.next-step__label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
