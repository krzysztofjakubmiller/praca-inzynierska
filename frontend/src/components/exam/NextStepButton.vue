<script setup lang="ts">
import { computed } from 'vue'
import { savedDiagnostic } from '@/diagnostic'
import { nextStep } from '@/maps/nextStep'
import type { MapProgress, TopicMap } from '@/maps/types'
import { TASK_FORMS, plural } from '@/utils/plural'
import { shortCount } from '@/utils/shortCount'

const props = defineProps<{
  map: TopicMap
  progress?: MapProgress<string>
  /** Pierwsza stacja z planu nauki. */
  planned?: string
  /** Stacje „Byle zdać”; zaczęty temat spoza nich ustępuje pierwszej stacji planu. */
  only?: readonly string[]
}>()

const text = computed(() => {
  const exam = props.map.examId
  const diagnosticWaits = !savedDiagnostic(exam).finished
  const step = nextStep(props.map, props.progress, diagnosticWaits, props.planned, props.only)
  if (step.kind === 'diagnostic') {
    const label = 'Arkusz diagnostyczny'
    return { label, spoken: label, to: { name: 'diagnostic', params: { exam } } }
  }
  if (step.kind === 'reviews') {
    return {
      label: `Powtórki · ${shortCount(step.count)}`,
      spoken: `Powtórki, ${step.count} ${plural(step.count, TASK_FORMS)}`,
      to: { name: 'reviews', params: { exam: props.map.examId } },
    }
  }
  const station = props.map.graph.stations[step.stationId]!
  const verb = props.progress?.lastStation === step.stationId ? 'Kontynuuj' : 'Zacznij'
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
