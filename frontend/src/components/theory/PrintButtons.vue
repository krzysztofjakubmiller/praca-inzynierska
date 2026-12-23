<script setup lang="ts">
defineProps<{ what: string }>()
const emit = defineEmits<{ print: [grayscale: boolean] }>()
</script>

<template>
  <div class="print no-print">
    <button
      v-for="grayscale in [false, true]"
      :key="String(grayscale)"
      type="button"
      class="print__button"
      @click="emit('print', grayscale)"
    >
      <svg
        class="print__icon"
        :class="{ 'print__icon--gray': grayscale }"
        viewBox="0 0 32 32"
        aria-hidden="true"
      >
        <path d="M9 11V4H23V11" />
        <rect class="print__body" x="4" y="11" width="24" height="12" rx="3" />
        <rect class="print__sheet" x="9" y="17" width="14" height="11" rx="1" />
        <circle class="print__ink print__ink--first" cx="12.4" cy="22.5" r="1.7" />
        <circle class="print__ink print__ink--second" cx="16" cy="22.5" r="1.7" />
        <circle class="print__ink print__ink--third" cx="19.6" cy="22.5" r="1.7" />
      </svg>
      <span>
        {{ what }}
        <span class="print__kind">{{ grayscale ? 'czarno-biało' : 'w kolorze' }}</span>
      </span>
    </button>
  </div>
</template>

<style scoped>
.print {
  display: grid;
  gap: 0.5rem;
  max-width: 24rem;
}

.print__button {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  padding: 0.65rem 1rem;
  border: 1px solid var(--hairline);
  border-radius: var(--radius-small);
  background: var(--surface);
  color: var(--ink);
  font: inherit;
  font-weight: 650;
  text-align: left;
  cursor: pointer;
}

.print__button:hover {
  border-color: var(--ink);
}

.print__kind {
  white-space: nowrap;
}

.print__icon {
  flex: none;
  width: 2.25rem;
  height: 2.25rem;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linejoin: round;
}

.print__body {
  fill: color-mix(in srgb, var(--exam-e8) 25%, var(--surface));
}

.print__sheet {
  fill: var(--surface);
}

.print__ink {
  stroke: none;
}

.print__ink--first {
  fill: var(--danger);
}

.print__ink--second {
  fill: var(--line-1);
}

.print__ink--third {
  fill: var(--exam-e8);
}

.print__icon--gray .print__body {
  fill: color-mix(in srgb, var(--ink) 12%, var(--surface));
}

.print__icon--gray .print__ink--first {
  fill: var(--ink);
}

.print__icon--gray .print__ink--second {
  fill: color-mix(in srgb, var(--ink) 60%, var(--surface));
}

.print__icon--gray .print__ink--third {
  fill: color-mix(in srgb, var(--ink) 30%, var(--surface));
}
</style>
